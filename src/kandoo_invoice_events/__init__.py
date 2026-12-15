"""Invoice lifecycle events — executable reference of PRODUCT-LOGIC §3/§8.

PO-approved semantics [M] pinned here (Kandoo PRODUCT-LOGIC, C# repo docs):

- §3: **cancel and return are new events, never deletion or edit of the
  original**.  The log is append-only; issued invoices are immutable.
- §3 [C]: **no display number before issue** — a draft carries none; issuing
  assigns one.
- §3 [M]: payment methods card reader / card-to-card / cash / credit, with the
  **remaining balance recorded** (derived here, never stored as an edit).
- §3 (2026-12-01): a sale with the customer-number switch OFF is issued
  **without a number** and gets **no SMS** — modelled by ``phone=None``.
- §8: accounting (sales, receivables) is **derived from events**; an automatic
  entry is never edited, a manual entry is a new event.
- §13: returns have **details** (a "return details" sub-page exists) — a
  return event carries line details and an amount.

Honest scope: the *semantics* above are PO-approved; the derived status names
(``partially_returned``/``returned``), the sales/receivable arithmetic
conventions, and the refusal/error codes are PROPOSED interpretations marked in
this module and in ``vectors/returns-event-parity-v1.json``.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable

Outcome = dict[str, Any]

PAYMENT_METHODS = ("card_reader", "card_to_card", "cash", "credit")


class ImmutableEventLogError(Exception):
    """Raised on any attempt to edit or delete history (never silently ignored)."""


@dataclass(frozen=True)
class Event:
    seq: int
    event_type: str
    at: int
    invoice_id: str | None
    payload: tuple[tuple[str, Any], ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "event_type": self.event_type,
            "at": self.at,
            "invoice_id": self.invoice_id,
            "payload": dict(self.payload),
        }


@dataclass
class _Invoice:
    invoice_id: str
    store_id: str
    store_name: str
    phone: str | None
    lines: tuple[tuple[str, Any], ...]  # (line_id, description, quantity, amount_rials)
    issued: bool = False
    display_number: int | None = None
    cancelled: bool = False


class InvoiceEventLog:
    """Append-only invoice event log with derived views (§3/§8).

    Every state change appends an event; there is no edit or delete path.
    Derived views (status, balances, store sales) are recomputed from the
    stream and never stored.  Deterministic under an injected clock and
    display-number counter.
    """

    def __init__(self, *, clock: Callable[[], int] | None = None) -> None:
        self._clock = clock or (lambda: int(time.time()))
        self._events: list[Event] = []
        self._invoices: dict[str, _Invoice] = {}
        self._display_by_store: dict[str, int] = {}

    # -- append-only write path -------------------------------------------

    def draft_invoice(
        self,
        invoice_id: str,
        *,
        store_id: str,
        store_name: str,
        lines: tuple[tuple[str, str, int, int], ...],
        phone: str | None = None,
    ) -> Outcome:
        """Create a draft.  ``phone=None`` models the §3 switch-OFF sale (no
        digital invoice, no SMS).  Lines are fixed at draft in this reference
        (draft-editing is out of scope; issued invoices are immutable)."""
        if invoice_id in self._invoices:
            return {"status": "ERROR", "error": "duplicate_invoice_id"}
        if not lines:
            return {"status": "ERROR", "error": "lines_required"}
        for _line_id, _description, quantity, amount_rials in lines:
            if quantity < 1 or amount_rials < 0:
                return {"status": "ERROR", "error": "invalid_line"}
        self._invoices[invoice_id] = _Invoice(
            invoice_id, store_id, store_name, phone, tuple(tuple(line) for line in lines))
        self._append("invoice_drafted", invoice_id, {
            "store_id": store_id,
            "phone": phone,
            "lines": [list(line) for line in lines],
        })
        return {"status": "OK", "invoice_id": invoice_id}

    def issue_invoice(self, invoice_id: str) -> Outcome:
        """§3 [C]: no display number before issue; issuing assigns one
        (per-store, starting at 1) and freezes the invoice."""
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            return {"status": "ERROR", "error": "unknown_invoice"}
        if invoice.issued:
            return {"status": "ERROR", "error": "already_issued"}
        invoice.issued = True
        invoice.display_number = self._display_by_store.get(invoice.store_id, 0) + 1
        self._display_by_store[invoice.store_id] = invoice.display_number
        self._append("invoice_issued", invoice_id, {
            "display_number": invoice.display_number,
            "store_id": invoice.store_id,
        })
        return {"status": "OK", "display_number": invoice.display_number}

    def sms_sent(self, invoice_id: str) -> Outcome:
        """§3/§5: the notification SMS exists only for invoices with a
        customer number; switch-OFF sales (phone=None) never get one."""
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            return {"status": "ERROR", "error": "unknown_invoice"}
        if not invoice.issued:
            return {"status": "ERROR", "error": "not_issued"}
        if invoice.phone is None:
            return {"status": "ERROR", "error": "no_customer_number"}
        self._append("sms_sent", invoice_id, {"phone": invoice.phone})
        return {"status": "OK"}

    def invoice_viewed(self, invoice_id: str) -> Outcome:
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            return {"status": "ERROR", "error": "unknown_invoice"}
        if not invoice.issued:
            return {"status": "ERROR", "error": "not_issued"}
        self._append("invoice_viewed", invoice_id, {})
        return {"status": "OK"}

    def record_payment(self, invoice_id: str, *, amount_rials: int, method: str) -> Outcome:
        """§3 payment methods; the remaining balance is derived (§8), never
        recorded as an edit of the invoice."""
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            return {"status": "ERROR", "error": "unknown_invoice"}
        if not invoice.issued:
            return {"status": "ERROR", "error": "not_issued"}
        if invoice.cancelled:
            return {"status": "ERROR", "error": "invoice_cancelled"}
        if method not in PAYMENT_METHODS:
            return {"status": "ERROR", "error": "unknown_payment_method"}
        if amount_rials <= 0:
            return {"status": "ERROR", "error": "invalid_amount"}
        self._append("payment_recorded", invoice_id, {
            "amount_rials": amount_rials, "method": method})
        return {"status": "OK"}

    def cancel_invoice(self, invoice_id: str, *, reason: str | None = None) -> Outcome:
        """§3: cancel is a **new event**, never deletion or edit of the
        original.  The invoice and all earlier events remain untouched."""
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            return {"status": "ERROR", "error": "unknown_invoice"}
        if not invoice.issued:
            return {"status": "ERROR", "error": "not_issued"}
        if invoice.cancelled:
            return {"status": "ERROR", "error": "already_cancelled"}
        invoice.cancelled = True
        self._append("invoice_cancelled", invoice_id, {"reason": reason})
        return {"status": "OK"}

    def record_return(
        self,
        invoice_id: str,
        *,
        amount_rials: int,
        lines: tuple[tuple[str, int], ...] = (),
    ) -> Outcome:
        """§3/§13: a return is a **new event** carrying details (line ids and
        returned amounts), never an edit of the original invoice.

        Cumulative returns may not exceed the invoice payable (a sale cannot
        return more than it sold — PROPOSED guard).  When line details are
        given their amounts must sum to ``amount_rials``.
        """
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            return {"status": "ERROR", "error": "unknown_invoice"}
        if not invoice.issued:
            return {"status": "ERROR", "error": "not_issued"}
        if invoice.cancelled:
            return {"status": "ERROR", "error": "invoice_cancelled"}
        if amount_rials <= 0:
            return {"status": "ERROR", "error": "invalid_amount"}
        if lines and sum(amount for _line_id, amount in lines) != amount_rials:
            return {"status": "ERROR", "error": "line_amount_mismatch"}
        known_lines = {line[0] for line in invoice.lines}
        if any(line_id not in known_lines for line_id, _amount in lines):
            return {"status": "ERROR", "error": "unknown_line"}
        payable = self._payable(invoice)
        already_returned = sum(
            dict(event.payload).get("amount_rials", 0)
            for event in self._events
            if event.invoice_id == invoice_id and event.event_type == "return_recorded")
        if already_returned + amount_rials > payable:
            return {"status": "ERROR", "error": "return_exceeds_payable"}
        self._append("return_recorded", invoice_id, {
            "amount_rials": amount_rials,
            "lines": [[line_id, amount] for line_id, amount in lines],
        })
        return {"status": "OK"}

    # -- derived views (never stored) --------------------------------------

    def invoice_view(self, invoice_id: str) -> Outcome:
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            return {"status": "ERROR", "error": "unknown_invoice"}
        events = [e for e in self._events if e.invoice_id == invoice_id]
        paid = sum(dict(e.payload).get("amount_rials", 0)
                   for e in events if e.event_type == "payment_recorded")
        returned = sum(dict(e.payload).get("amount_rials", 0)
                       for e in events if e.event_type == "return_recorded")
        payable = self._payable(invoice)
        # PROPOSED derived-view conventions (§8 "derived from events"):
        # net sale = payable - returns; remaining balance = net - paid.
        status = self._derived_status(invoice, events, payable, returned)
        return {
            "status": "OK",
            "invoice": {
                "invoice_id": invoice.invoice_id,
                "store_id": invoice.store_id,
                "phone": invoice.phone,
                "display_number": invoice.display_number,
                "payable_rials": payable,
                "paid_rials": paid,
                "returned_rials": returned,
                "net_sale_rials": payable - returned,
                "remaining_balance_rials": payable - returned - paid,
                "derived_status": status,
                "event_types": [e.event_type for e in events],
            },
        }

    def store_sales(self, store_id: str) -> Outcome:
        """§8: sales and receivables derived from the event stream.  PROPOSED
        convention: cancelled invoices are excluded entirely; receivables are
        the sum of remaining balances (payable - returns - paid)."""
        gross = net = receivables = 0
        for invoice in self._invoices.values():
            if invoice.store_id != store_id or not invoice.issued or invoice.cancelled:
                continue
            view = self.invoice_view(invoice.invoice_id)["invoice"]
            gross += view["payable_rials"]
            net += view["net_sale_rials"]
            receivables += view["remaining_balance_rials"]
        return {"status": "OK", "store_id": store_id,
                "gross_sales_rials": gross, "net_sales_rials": net,
                "receivables_rials": receivables}

    def events(self, invoice_id: str | None = None) -> list[dict[str, Any]]:
        return [e.as_dict() for e in self._events
                if invoice_id is None or e.invoice_id == invoice_id]

    # -- internals ---------------------------------------------------------

    def _append(self, event_type: str, invoice_id: str | None, payload: dict[str, Any]) -> None:
        self._events.append(Event(
            seq=len(self._events) + 1,
            event_type=event_type,
            at=self._clock(),
            invoice_id=invoice_id,
            payload=tuple(sorted(payload.items(), key=lambda kv: kv[0])),
        ))

    @staticmethod
    def _payable(invoice: _Invoice) -> int:
        return sum(int(line[3]) for line in invoice.lines)

    @staticmethod
    def _derived_status(invoice: _Invoice, events: list[Event], payable: int, returned: int) -> str:
        # PROPOSED priority: cancelled > returned > partially_returned >
        # viewed > sms_sent > issued > draft.
        if invoice.cancelled:
            return "cancelled"
        if returned >= payable:
            return "returned"
        if returned > 0:
            return "partially_returned"
        types = [e.event_type for e in events]
        if "invoice_viewed" in types:
            return "viewed"
        if "sms_sent" in types:
            return "sms_sent"
        if invoice.issued:
            return "issued"
        return "draft"
