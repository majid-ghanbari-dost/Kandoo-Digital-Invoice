"""Deterministic engine for the customer-link/OTP path (PRODUCT-LOGIC §5).

State machine over synthetic clocks and injectable code/token factories; every
refusal in the §5 rules collapses into one byte-identical generic reply so a
caller can never learn whether a number has invoices, is locked, or is out of
codes.  See the package docstring for the PO-approved rule citations and the
honest scope note.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Callable

Outcome = dict[str, Any]

# The one generic refusal body.  §5 "otherwise no SMS and a generic reply":
# identical for *every* refusal reason (no invoice for the number, code budget
# exhausted, locked, device daily number budget exhausted).  The wire status
# name "GENERIC" is a PROPOSED mapping — the customer-API proposal does not
# define one yet; the required property (identical reply, no SMS) is §5 [M].
GENERIC_REPLY: dict[str, Any] = {"status": "GENERIC"}


@dataclass(frozen=True)
class OtpPolicy:
    """All limits are configurable (§5 "all values configurable"); the
    defaults are the values written in PRODUCT-LOGIC §5."""

    codes_per_notification: int = 2        # §5: two verification codes per notification SMS
    wrong_entries_lock: int = 3            # §5: 3 wrong entries lock
    device_numbers_per_day: int = 3        # §5: one device ≤ 3 different numbers per day
    ip_requests_per_window: int = 5        # §5: per-IP limits
    ip_window_seconds: int = 60
    session_ttl_seconds: int = 3600

    def __post_init__(self) -> None:
        for name in ("codes_per_notification", "wrong_entries_lock",
                     "device_numbers_per_day", "ip_requests_per_window",
                     "ip_window_seconds", "session_ttl_seconds"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name} must be >= 1")


@dataclass
class _Invoice:
    invoice_id: str
    store_id: str
    store_name: str
    display_number: int
    phone: str
    payment_status: str  # "paid" | "balance_due"
    payable_rials: int = 0
    line_items: tuple[Any, ...] = ()
    seen: bool = False


@dataclass
class _Challenge:
    challenge_id: str
    phone: str
    device: str
    code: str
    idempotency_key: str | None
    consumed: bool = False


@dataclass
class _State:
    invoices: dict[str, list[_Invoice]] = field(default_factory=dict)
    print_only: list[dict[str, Any]] = field(default_factory=list)
    notifications: dict[str, int] = field(default_factory=dict)
    code_budget: dict[str, int] = field(default_factory=dict)
    wrong_entries: dict[str, int] = field(default_factory=dict)
    device_numbers: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    ip_windows: dict[str, tuple[int, int]] = field(default_factory=dict)
    challenges: dict[str, _Challenge] = field(default_factory=dict)
    idempotency: dict[tuple[str, str, str], str] = field(default_factory=dict)
    sessions: dict[str, tuple[str, str, int]] = field(default_factory=dict)
    remembered: set[tuple[str, str]] = field(default_factory=set)


class CustomerOtpEngine:
    """Executable reference of the §5 rules; deterministic under injected
    clock, code factory, token factory and challenge-id factory."""

    def __init__(
        self,
        policy: OtpPolicy | None = None,
        *,
        clock: Callable[[], int] | None = None,
        code_factory: Callable[[str, int], str] | None = None,
        token_factory: Callable[[], str] | None = None,
        challenge_factory: Callable[[], str] | None = None,
    ) -> None:
        self.policy = policy or OtpPolicy()
        self._clock = clock or (lambda: int(time.time()))
        self._code_factory = code_factory or (lambda phone, seq: secrets.token_hex(4))
        self._token_factory = token_factory or (lambda: secrets.token_hex(8))
        self._challenge_factory = challenge_factory or (lambda: secrets.token_hex(8))
        self._state = _State()
        self._code_seq = 0

    # -- registration (Hub side) -------------------------------------------

    def register_invoice(
        self,
        invoice_id: str,
        *,
        store_id: str,
        store_name: str,
        display_number: int,
        phone: str,
        payment_status: str = "balance_due",
        payable_rials: int = 0,
        line_items: tuple[Any, ...] = (),
    ) -> None:
        """Register a digital invoice (issued with a customer number).
        Returns {"status": "OK"}."""
        if not phone:
            raise ValueError("digital invoices require a customer number; "
                             "use register_print_only_invoice for switch-OFF sales")
        if payment_status not in ("paid", "balance_due"):
            raise ValueError("payment_status must be 'paid' or 'balance_due'")
        self._state.invoices.setdefault(phone, []).append(_Invoice(
            invoice_id, store_id, store_name, display_number, phone,
            payment_status, payable_rials, tuple(line_items),
        ))
        return {"status": "OK"}

    def register_print_only_invoice(
        self,
        invoice_id: str,
        *,
        store_id: str,
        store_name: str,
        display_number: int,
    ) -> dict[str, Any]:
        """§3 switch OFF: no digital invoice, no SMS, never visible in the
        customer app; a printed copy stays optional.  Recorded only in a
        print-only ledger for auditability."""
        record = {
            "status": "PRINT_ONLY",
            "invoice_id": invoice_id, "store_id": store_id,
            "store_name": store_name, "display_number": display_number,
            "digital_invoice": False, "sms": False,
        }
        self._state.print_only.append(record)
        return dict(record)

    def notification_sent(self, phone: str, invoice_id: str) -> dict[str, Any]:
        """The store sent the fixed-link invoice-notification SMS for this
        number (§2/§5).  Grants codes_per_notification verification codes."""
        if not any(inv.invoice_id == invoice_id for inv in self._state.invoices.get(phone, ())):
            raise ValueError("notification requires an invoice for that number")
        self._state.notifications[phone] = self._state.notifications.get(phone, 0) + 1
        self._state.code_budget[phone] = (
            self._state.code_budget.get(phone, 0) + self.policy.codes_per_notification
        )
        return {"status": "NOTIFICATION_RECORDED", "codes_granted": self.policy.codes_per_notification}

    # -- the fixed link and the OTP path -----------------------------------

    def open_fixed_link(self) -> dict[str, Any]:
        """§2: one fixed SMS link for all invoices; the page shows the OTP
        screen and never any invoice identity before verification."""
        return {"status": "OTP_SCREEN", "link": "fixed", "invoice_identity_exposed": False}

    def request_code(
        self,
        phone: str,
        *,
        device: str,
        ip: str,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Ask for a verification code for `phone`.

        Refusals (no invoice / no codes left / locked / device number budget)
        all return the identical GENERIC_REPLY and send no SMS.  Per-IP
        exhaustion returns RATE_LIMITED (retry_after_seconds), matching the
        throttle-vector vocabulary.
        """
        state = self._state
        if idempotency_key is not None:
            key = (idempotency_key, phone, device)
            known = state.idempotency.get(key)
            if known is not None:
                return {"status": "DUPLICATE", "challenge_id": known}

        # per-IP limit (§5): counted on every attempt, before any other rule.
        if not self._ip_allows(ip):
            return {"status": "RATE_LIMITED", "retry_after_seconds": self.policy.ip_window_seconds}

        # one device may try at most N different numbers per day (§5): every
        # attempt counts, even for numbers without invoices (anti-scanning).
        day = self._day()
        device_key = (device, day)
        tried = state.device_numbers.setdefault(device_key, set())
        if phone not in tried and len(tried) >= self.policy.device_numbers_per_day:
            return dict(GENERIC_REPLY)
        tried.add(phone)

        # 3 wrong entries lock (§5): a locked number gets the generic reply.
        if state.wrong_entries.get(phone, 0) >= self.policy.wrong_entries_lock:
            return dict(GENERIC_REPLY)

        # code-request gate (§5): at least one invoice must exist for the
        # number; otherwise no SMS and a generic reply.
        if not state.invoices.get(phone):
            return dict(GENERIC_REPLY)

        # two codes per notification (§5): no budget left → generic reply.
        if state.code_budget.get(phone, 0) <= 0:
            return dict(GENERIC_REPLY)

        self._code_seq += 1
        challenge_id = self._challenge_factory()
        code = self._code_factory(phone, self._code_seq)
        state.code_budget[phone] -= 1
        state.challenges[challenge_id] = _Challenge(
            challenge_id, phone, device, code, idempotency_key)
        if idempotency_key is not None:
            state.idempotency[(idempotency_key, phone, device)] = challenge_id
        return {"status": "OTP_SENT", "challenge_id": challenge_id}

    def verify_code(
        self,
        challenge_id: str,
        code: str,
        *,
        device: str,
        ip: str,
    ) -> dict[str, Any]:
        """Verify an entered code.  Wrong codes count toward the §5 lock;
        wrong-device and replay attempts are protocol errors (INVALID) and do
        not count as code entries.  A successful verify issues a session and
        marks the device remembered (§5)."""
        state = self._state
        if not self._ip_allows(ip):
            return {"status": "RATE_LIMITED", "retry_after_seconds": self.policy.ip_window_seconds}
        challenge = state.challenges.get(challenge_id)
        if challenge is None or challenge.consumed or challenge.device != device:
            return {"status": "INVALID"}
        if state.wrong_entries.get(challenge.phone, 0) >= self.policy.wrong_entries_lock:
            return dict(GENERIC_REPLY)
        if code != challenge.code:
            # a wrong entry is always INVALID (it describes the entry); the
            # lock it may cause blocks subsequent operations generically.
            state.wrong_entries[challenge.phone] = (
                state.wrong_entries.get(challenge.phone, 0) + 1)
            return {"status": "INVALID"}
        challenge.consumed = True
        token = self._token_factory()
        state.sessions[token] = (challenge.phone, device, self._clock())
        state.remembered.add((challenge.phone, device))
        return {"status": "OK", "token": token}

    def logout(self, token: str) -> dict[str, Any]:
        session = self._state.sessions.get(token)
        if session is None:
            return {"status": "UNAUTHENTICATED"}
        del self._state.sessions[token]
        return {"status": "REVOKED"}

    # -- the pairing outcome ----------------------------------------------

    def list_invoices(self, token: str) -> dict[str, Any]:
        """After OTP login the customer sees all invoices of that number
        grouped by store, with badges (paid / balance due / new) and the
        'new invoice from <store>' banner (§5)."""
        phone = self._authenticated(token)
        if phone is None:
            return {"status": "UNAUTHENTICATED"}
        stores: list[dict[str, Any]] = []
        banner_stores: list[str] = []
        for inv in self._state.invoices.get(phone, ()):
            # PROPOSED transition interpretation (structure is §5 [M]): an
            # invoice keeps its 'new' badge until opened in invoice_detail;
            # listing never changes state.
            badge = "new" if not inv.seen else inv.payment_status
            if not inv.seen and inv.store_name not in banner_stores:
                banner_stores.append(inv.store_name)
            entry = next((s for s in stores if s["store_id"] == inv.store_id), None)
            if entry is None:
                entry = {"store_id": inv.store_id, "store_name": inv.store_name, "invoices": []}
                stores.append(entry)
            entry["invoices"].append({
                "invoice_id": inv.invoice_id,
                "display_number": inv.display_number,
                "badge": badge,
            })
        # §5 wording of the banner text is undecided ([?]); the structural
        # requirement is a banner naming the store(s) with new invoices.  The
        # key is always present (empty when nothing is new) so parity vectors
        # can assert its absence exactly.
        return {"status": "OK", "stores": stores, "banner_stores": banner_stores}

    def invoice_detail(self, token: str, store_id: str, invoice_id: str) -> dict[str, Any]:
        phone = self._authenticated(token)
        if phone is None:
            return {"status": "UNAUTHENTICATED"}
        for inv in self._state.invoices.get(phone, ()):
            if inv.store_id == store_id and inv.invoice_id == invoice_id:
                inv.seen = True
                return {"status": "OK", "invoice": {
                    "store_id": inv.store_id,
                    "invoice_id": inv.invoice_id,
                    "display_number": inv.display_number,
                    "payable_rials": inv.payable_rials,
                    "line_items": list(inv.line_items),
                }}
        return {"status": "NOT_FOUND"}

    # -- admin (PO) --------------------------------------------------------

    def admin_reset_counter(self, phone: str) -> dict[str, Any]:
        """§5: after code-counter exhaustion the customer contacts support and
        the PO resets the counter in the admin page.  One admin reset restores
        the code budget and clears the wrong-entry lock (the lock-release path
        is otherwise unspecified in §5; recorded as an interpretation)."""
        state = self._state
        state.code_budget[phone] = self.policy.codes_per_notification
        state.wrong_entries.pop(phone, None)
        return {"status": "COUNTER_RESET", "code_budget": self.policy.codes_per_notification}

    # -- inspection (for tests / parity reports) ---------------------------

    def is_verified_device(self, phone: str, device: str) -> bool:
        """§5: a verified device is remembered.  The precise privilege of a
        remembered device is not specified in §5; this reference exposes the
        state and invents no behavior for it."""
        return (phone, device) in self._state.remembered

    def code_budget(self, phone: str) -> int:
        return self._state.code_budget.get(phone, 0)

    def wrong_entries(self, phone: str) -> int:
        return self._state.wrong_entries.get(phone, 0)

    def print_only_invoices(self) -> list[dict[str, Any]]:
        return [dict(record) for record in self._state.print_only]

    # -- internals ---------------------------------------------------------

    def _authenticated(self, token: str) -> str | None:
        session = self._state.sessions.get(token)
        if session is None:
            return None
        phone, _device, issued_at = session
        if self._clock() - issued_at > self.policy.session_ttl_seconds:
            del self._state.sessions[token]
            return None
        return phone

    def _ip_allows(self, ip: str) -> bool:
        now = self._clock()
        window_start, count = self._state.ip_windows.get(ip, (now, 0))
        if now - window_start >= self.policy.ip_window_seconds:
            window_start, count = now, 0
        if count >= self.policy.ip_requests_per_window:
            self._state.ip_windows[ip] = (window_start, count)
            return False
        self._state.ip_windows[ip] = (window_start, count + 1)
        return True

    def _day(self) -> str:
        return time.strftime("%Y-%m-%d", time.gmtime(self._clock()))
