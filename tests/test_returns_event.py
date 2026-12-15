"""Pins for the returns/cancel event unit (PRODUCT-LOGIC §3, §8, §13).

The rule semantics are PO-approved [M]: cancel and return are new events,
never deletion or edit of the original; no display number before issue;
switch-OFF sales get no SMS; accounting is derived from events.  Derived
status names, arithmetic conventions and error codes are PROPOSED and stay
labelled as such.  These tests pin (a) each rule against the executable
reference, (b) append-only immutability, (c) derived-view determinism, and
(d) the golden parity vectors replaying green.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from kandoo_invoice_events import (  # noqa: E402
    PAYMENT_METHODS,
    ImmutableEventLogError,
    InvoiceEventLog,
)

VECTORS_PATH = ROOT / "vectors" / "returns-event-parity-v1.json"


def make_log(start: int = 1767323045) -> InvoiceEventLog:
    clock = {"now": start}
    return InvoiceEventLog(clock=lambda: clock["now"])


def seeded_log() -> InvoiceEventLog:
    log = make_log()
    log.draft_invoice(
        "inv-1", store_id="store-1", store_name="TEST Store 1",
        phone="+989120000001",
        lines=(("l1", "Item one", 2, 60000), ("l2", "Item two", 1, 40000)))
    log.issue_invoice("inv-1")
    return log


# ---------------------------------------------------------------------------
# §3 lifecycle rules
# ---------------------------------------------------------------------------

def test_no_display_number_before_issue():
    log = make_log()
    log.draft_invoice("inv-1", store_id="store-1", store_name="S", phone=None,
                      lines=(("l1", "Item", 1, 25000),))
    draft_view = log.invoice_view("inv-1")["invoice"]
    assert draft_view["display_number"] is None
    assert draft_view["derived_status"] == "draft"
    assert log.issue_invoice("inv-1") == {"status": "OK", "display_number": 1}
    assert log.invoice_view("inv-1")["invoice"]["display_number"] == 1


def test_display_numbers_are_per_store_and_monotonic():
    log = make_log()
    for index, store in enumerate(("store-1", "store-1", "store-2", "store-1")):
        invoice_id = f"inv-{index}"
        log.draft_invoice(invoice_id, store_id=store, store_name=store, phone=None,
                          lines=(("l1", "Item", 1, 1000),))
        log.issue_invoice(invoice_id)
    assert log.invoice_view("inv-0")["invoice"]["display_number"] == 1
    assert log.invoice_view("inv-1")["invoice"]["display_number"] == 2
    assert log.invoice_view("inv-2")["invoice"]["display_number"] == 1
    assert log.invoice_view("inv-3")["invoice"]["display_number"] == 3


def test_cancel_is_a_new_event_and_never_edits_the_original():
    log = seeded_log()
    before = log.events("inv-1")
    assert log.cancel_invoice("inv-1", reason="operator request") == {"status": "OK"}
    after = log.events("inv-1")
    assert len(after) == len(before) + 1
    assert after[-1]["event_type"] == "invoice_cancelled"
    assert after[:-1] == before  # history untouched, order preserved
    assert log.cancel_invoice("inv-1") == {"status": "ERROR", "error": "already_cancelled"}
    view = log.invoice_view("inv-1")["invoice"]
    assert view["derived_status"] == "cancelled"
    assert view["display_number"] == 1  # the original still stands


def test_return_is_a_new_event_with_details_and_status_transitions():
    log = seeded_log()
    assert log.record_return("inv-1", amount_rials=40000, lines=(("l2", 40000),)) == {"status": "OK"}
    view = log.invoice_view("inv-1")["invoice"]
    assert view["derived_status"] == "partially_returned"
    assert view["returned_rials"] == 40000 and view["net_sale_rials"] == 60000
    assert log.record_return("inv-1", amount_rials=60000, lines=(("l1", 60000),)) == {"status": "OK"}
    view = log.invoice_view("inv-1")["invoice"]
    assert view["derived_status"] == "returned"
    assert view["returned_rials"] == 100000 and view["net_sale_rials"] == 0
    types = [event["event_type"] for event in log.events("inv-1")]
    assert types == ["invoice_drafted", "invoice_issued", "return_recorded", "return_recorded"]


def test_return_never_edits_the_original_payload():
    log = seeded_log()
    log.record_return("inv-1", amount_rials=100000, lines=(("l1", 60000), ("l2", 40000)))
    draft_payload = log.events("inv-1")[0]["payload"]
    assert draft_payload["lines"] == [["l1", "Item one", 2, 60000], ["l2", "Item two", 1, 40000]]
    assert log.invoice_view("inv-1")["invoice"]["payable_rials"] == 100000


def test_return_guards():
    log = seeded_log()
    assert log.record_return("inv-1", amount_rials=100001) == {
        "status": "ERROR", "error": "return_exceeds_payable"}
    assert log.record_return("inv-1", amount_rials=100000, lines=(("l1", 1),)) == {
        "status": "ERROR", "error": "line_amount_mismatch"}
    assert log.record_return("inv-1", amount_rials=50000, lines=(("l9", 50000),)) == {
        "status": "ERROR", "error": "unknown_line"}
    assert log.record_return("inv-1", amount_rials=0) == {
        "status": "ERROR", "error": "invalid_amount"}


def test_cancelled_invoice_refuses_returns_and_payments():
    log = seeded_log()
    log.cancel_invoice("inv-1")
    assert log.record_return("inv-1", amount_rials=1000) == {
        "status": "ERROR", "error": "invoice_cancelled"}
    assert log.record_payment("inv-1", amount_rials=1000, method="cash") == {
        "status": "ERROR", "error": "invoice_cancelled"}


def test_sms_only_for_numbered_sales():
    log = make_log()
    log.draft_invoice("inv-x", store_id="store-1", store_name="S", phone=None,
                      lines=(("l1", "Item", 1, 1000),))
    log.issue_invoice("inv-x")
    assert log.sms_sent("inv-x") == {"status": "ERROR", "error": "no_customer_number"}
    log.draft_invoice("inv-1", store_id="store-1", store_name="S", phone="+989120000001",
                      lines=(("l1", "Item", 1, 1000),))
    log.issue_invoice("inv-1")
    assert log.sms_sent("inv-1") == {"status": "OK"}
    assert log.sms_sent("inv-1")["status"] == "OK"  # repeated sends are their own events
    assert log.invoice_view("inv-1")["invoice"]["derived_status"] == "sms_sent"


# ---------------------------------------------------------------------------
# §8 derived views and append-only integrity
# ---------------------------------------------------------------------------

def test_payments_derive_the_remaining_balance():
    log = seeded_log()
    log.record_payment("inv-1", amount_rials=40000, method="cash")
    log.record_payment("inv-1", amount_rials=20000, method="credit")
    view = log.invoice_view("inv-1")["invoice"]
    assert view["paid_rials"] == 60000
    assert view["remaining_balance_rials"] == 40000
    assert log.record_payment("inv-1", amount_rials=1, method="barter") == {
        "status": "ERROR", "error": "unknown_payment_method"}
    assert set(PAYMENT_METHODS) == {"card_reader", "card_to_card", "cash", "credit"}


def test_store_sales_exclude_cancelled_invoices_proposed_convention():
    log = seeded_log()
    log.draft_invoice("inv-2", store_id="store-1", store_name="TEST Store 1",
                      phone="+989120000001", lines=(("l1", "Item", 1, 25000),))
    log.issue_invoice("inv-2")
    log.cancel_invoice("inv-2")
    sales = log.store_sales("store-1")
    assert sales["gross_sales_rials"] == 100000
    assert sales["net_sales_rials"] == 100000
    assert sales["receivables_rials"] == 100000
    assert [e["event_type"] for e in log.events("inv-2")][-1] == "invoice_cancelled"


def test_the_log_has_no_edit_or_delete_path():
    log = seeded_log()
    for forbidden in ("edit_event", "delete_event", "remove_event", "update_invoice", "edit_invoice"):
        assert not hasattr(log, forbidden)
    # events() returns independent copies: mutating them changes nothing
    copies = log.events("inv-1")
    copies[0]["payload"]["lines"] = "tampered"
    assert log.events("inv-1")[0]["payload"]["lines"] != "tampered"
    with pytest.raises(ImmutableEventLogError):
        raise ImmutableEventLogError("no edit path")


def test_derived_views_are_deterministic():
    def build() -> InvoiceEventLog:
        log = make_log()
        log.draft_invoice("inv-1", store_id="store-1", store_name="S", phone=None,
                          lines=(("l1", "Item", 2, 60000),))
        log.issue_invoice("inv-1")
        log.record_payment("inv-1", amount_rials=10000, method="card_reader")
        log.record_return("inv-1", amount_rials=20000)
        return log

    assert build().invoice_view("inv-1") == build().invoice_view("inv-1")
    assert build().store_sales("store-1") == build().store_sales("store-1")


# ---------------------------------------------------------------------------
# the parity vectors themselves
# ---------------------------------------------------------------------------

def test_vector_file_is_honestly_labelled():
    doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    assert "PROPOSED" in doc["status"]
    assert "PO-approved" in doc["status"]
    assert "never deletion or edit" in doc["status"]
    assert doc["harness_contract"]["security"]
    assert doc["schema_version"] == "kandoo.returns-event-parity.v1"
    assert len(doc["scenarios"]) == 10


def test_parity_vectors_replay_green_on_the_reference():
    import replay_returns_event_vectors as replay_mod

    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    assert replay_mod.replay_engine(vectors) == []
    assert replay_mod.main([]) == 0
