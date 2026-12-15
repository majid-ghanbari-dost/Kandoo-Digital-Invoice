"""Pins for the customer-link/OTP path unit (PRODUCT-LOGIC §5, §2, §3).

The rule semantics are PO-approved [M]; wire shapes mirror the PROPOSED
customer API and stay labelled PROPOSED.  These tests pin (a) each §5 rule
against the executable reference, (b) the single-generic-reply property,
(c) the §3 customer-number-switch exclusion, (d) policy configurability,
and (e) the golden parity vectors replaying green (the parity loop any other
implementation must match).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from kandoo_customer_otp import (  # noqa: E402
    GENERIC_REPLY,
    CustomerOtpEngine,
    OtpPolicy,
)

VECTORS_PATH = ROOT / "vectors" / "customer-otp-parity-v1.json"


class Clock:
    def __init__(self, start: int = 1767323045) -> None:
        self.now = start

    def __call__(self) -> int:
        return self.now

    def advance(self, seconds: int) -> None:
        self.now += seconds


def make_engine(**policy_overrides) -> tuple[CustomerOtpEngine, Clock]:
    clock = Clock()
    seq = {"challenge": 0, "token": 0}

    def next_challenge() -> str:
        seq["challenge"] += 1
        return f"ch-{seq['challenge']}"

    def next_token() -> str:
        seq["token"] += 1
        return f"tok-{seq['token']}"

    engine = CustomerOtpEngine(
        OtpPolicy(**policy_overrides) if policy_overrides else OtpPolicy(),
        clock=clock,
        code_factory=lambda phone, n: "000000",
        challenge_factory=next_challenge,
        token_factory=next_token,
    )
    return engine, clock


def seeded_engine(**policy_overrides) -> tuple[CustomerOtpEngine, Clock]:
    policy_overrides.setdefault("ip_requests_per_window", 50)
    engine, clock = make_engine(**policy_overrides)
    engine.register_invoice(
        "inv-a1", store_id="store-1", store_name="TEST Store 1",
        display_number=7, phone="+989120000001", payment_status="paid",
    )
    engine.notification_sent("+989120000001", "inv-a1")
    return engine, clock


# ---------------------------------------------------------------------------
# §5 rules, one pin each
# ---------------------------------------------------------------------------

def test_request_gate_requires_an_invoice_and_replies_generically():
    engine, _ = seeded_engine()
    first = engine.request_code("+989120000002", device="d1", ip="192.0.2.1")
    second = engine.request_code("+989120000002", device="d1", ip="192.0.2.1")
    assert first == GENERIC_REPLY
    assert second == GENERIC_REPLY


def test_two_codes_per_notification_and_po_reset():
    engine, _ = seeded_engine()
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1") == GENERIC_REPLY
    assert engine.code_budget("+989120000001") == 0
    engine.admin_reset_counter("+989120000001")
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"


def test_notification_grants_another_two_codes():
    engine, _ = seeded_engine()
    engine.request_code("+989120000001", device="d1", ip="192.0.2.1")
    engine.request_code("+989120000001", device="d1", ip="192.0.2.1")
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1") == GENERIC_REPLY
    engine.notification_sent("+989120000001", "inv-a1")
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"


def test_three_wrong_entries_lock_and_reset_releases():
    engine, _ = seeded_engine()
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    for wrong in ("111111", "222222", "333333"):
        assert engine.verify_code(challenge, wrong, device="d1", ip="192.0.2.1")["status"] == "INVALID"
    assert engine.wrong_entries("+989120000001") == 3
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1") == GENERIC_REPLY
    assert engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1") == GENERIC_REPLY
    engine.admin_reset_counter("+989120000001")
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"


def test_wrong_code_counting_is_per_entry_not_protocol_errors():
    engine, _ = seeded_engine()
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    assert engine.verify_code(challenge, "000000", device="OTHER", ip="192.0.2.1")["status"] == "INVALID"
    assert engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")["status"] == "OK"
    assert engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")["status"] == "INVALID"
    assert engine.wrong_entries("+989120000001") == 0  # wrong-device and replay are not code entries


def test_device_daily_number_budget_counts_every_attempt():
    engine, _ = make_engine(ip_requests_per_window=50)
    for phone in ("+989120000001", "+989120000002", "+989120000004"):
        engine.register_invoice(
            f"inv-{phone[-1]}", store_id="store-1", store_name="TEST Store 1",
            display_number=7, phone=phone, payment_status="paid")
        engine.notification_sent(phone, f"inv-{phone[-1]}")
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    assert engine.request_code("+989120000002", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    # an invoice-less number still consumes a slot (anti-scanning, §5 "try")
    assert engine.request_code("+989120000003", device="d1", ip="192.0.2.1") == GENERIC_REPLY
    # 4th distinct number for the same device: generic even with codes ready
    assert engine.request_code("+989120000004", device="d1", ip="192.0.2.1") == GENERIC_REPLY
    # an already-tried number is not a new number
    assert engine.request_code("+989120000002", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    # another device has its own budget
    assert engine.request_code("+989120000004", device="d2", ip="192.0.2.1")["status"] == "OTP_SENT"


def test_per_ip_limit_is_configurable_and_window_rolls():
    engine, clock = make_engine(ip_requests_per_window=2, ip_window_seconds=60)
    engine.register_invoice(
        "inv-a1", store_id="store-1", store_name="TEST Store 1",
        display_number=7, phone="+989120000001", payment_status="paid")
    for _ in range(2):
        engine.notification_sent("+989120000001", "inv-a1")
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    limited = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")
    assert limited == {"status": "RATE_LIMITED", "retry_after_seconds": 60}
    assert engine.request_code("+989120000001", device="d2", ip="192.0.2.2")["status"] == "OTP_SENT"
    clock.advance(61)
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"


def test_verified_device_is_remembered_without_invented_privileges():
    engine, _ = seeded_engine()
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    assert engine.is_verified_device("+989120000001", "d1") is False
    engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")
    assert engine.is_verified_device("+989120000001", "d1") is True
    assert engine.is_verified_device("+989120000001", "d2") is False


def test_fixed_link_exposes_no_invoice_identity():
    engine, _ = seeded_engine()
    assert engine.open_fixed_link() == {
        "status": "OTP_SCREEN", "link": "fixed", "invoice_identity_exposed": False}


# ---------------------------------------------------------------------------
# generic-reply identity: refusals never leak which rule refused
# ---------------------------------------------------------------------------

def test_every_refusal_is_the_same_generic_reply():
    engine, _ = make_engine(wrong_entries_lock=1, device_numbers_per_day=1,
                            ip_requests_per_window=50)
    engine.register_invoice(
        "inv-a1", store_id="store-1", store_name="TEST Store 1",
        display_number=7, phone="+989120000001", payment_status="paid")
    engine.notification_sent("+989120000001", "inv-a1")
    # no-invoice refusal
    refusals = [engine.request_code("+989120000002", device="d1", ip="192.0.2.1")]
    # device budget refusal (2nd distinct number)
    refusals.append(engine.request_code("+989120000003", device="d1", ip="192.0.2.1"))
    # lock refusal (1 wrong entry with wrong_entries_lock=1) and budget refusal
    challenge = engine.request_code("+989120000001", device="d9", ip="192.0.2.9")["challenge_id"]
    engine.verify_code(challenge, "999999", device="d9", ip="192.0.2.9")
    refusals.append(engine.request_code("+989120000001", device="d9", ip="192.0.2.9"))
    refusals.append(engine.verify_code(challenge, "000000", device="d9", ip="192.0.2.9"))
    assert refusals == [GENERIC_REPLY] * 4
    assert all(r is not GENERIC_REPLY for r in refusals)  # safe copies, identical bodies


# ---------------------------------------------------------------------------
# §3 customer-number-switch exclusion (2026-12-01)
# ---------------------------------------------------------------------------

def test_switch_off_sale_gets_no_digital_invoice_no_sms_and_no_customer_visibility():
    engine, _ = seeded_engine()
    ledger = engine.register_print_only_invoice(
        "inv-x1", store_id="store-1", store_name="TEST Store 1", display_number=99)
    assert ledger["digital_invoice"] is False and ledger["sms"] is False
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    token = engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")["token"]
    listed = engine.list_invoices(token)
    listed_ids = [i["invoice_id"] for s in listed["stores"] for i in s["invoices"]]
    assert "inv-x1" not in listed_ids
    assert engine.invoice_detail(token, "store-1", "inv-x1") == {"status": "NOT_FOUND"}


def test_register_invoice_without_number_is_rejected():
    engine, _ = make_engine()
    with pytest.raises(ValueError):
        engine.register_invoice(
            "inv-x2", store_id="store-1", store_name="TEST Store 1",
            display_number=1, phone="")


# ---------------------------------------------------------------------------
# pairing outcome: grouping, badges, banner (§5)
# ---------------------------------------------------------------------------

def test_list_groups_by_store_with_badges_and_new_banner():
    engine, _ = seeded_engine()
    engine.register_invoice(
        "inv-a2", store_id="store-1", store_name="TEST Store 1",
        display_number=8, phone="+989120000001", payment_status="balance_due")
    engine.register_invoice(
        "inv-a3", store_id="store-2", store_name="TEST Store 2",
        display_number=9, phone="+989120000001", payment_status="paid")
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    token = engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")["token"]
    first = engine.list_invoices(token)
    assert [s["store_id"] for s in first["stores"]] == ["store-1", "store-2"]
    assert first["banner_stores"] == ["TEST Store 1", "TEST Store 2"]
    assert all(i["badge"] == "new" for s in first["stores"] for i in s["invoices"])
    engine.invoice_detail(token, "store-1", "inv-a1")
    second = engine.list_invoices(token)
    badges = {i["invoice_id"]: i["badge"] for s in second["stores"] for i in s["invoices"]}
    assert badges == {"inv-a1": "paid", "inv-a2": "new", "inv-a3": "new"}
    engine.invoice_detail(token, "store-1", "inv-a2")
    engine.invoice_detail(token, "store-2", "inv-a3")
    third = engine.list_invoices(token)
    badges = {i["invoice_id"]: i["badge"] for s in third["stores"] for i in s["invoices"]}
    assert badges == {"inv-a1": "paid", "inv-a2": "balance_due", "inv-a3": "paid"}
    assert third["banner_stores"] == []


def test_session_logout_and_ttl_expiry():
    engine, clock = seeded_engine(session_ttl_seconds=120)
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    token = engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")["token"]
    assert engine.list_invoices(token)["status"] == "OK"
    assert engine.logout(token) == {"status": "REVOKED"}
    assert engine.list_invoices(token) == {"status": "UNAUTHENTICATED"}
    assert engine.logout(token) == {"status": "UNAUTHENTICATED"}
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    token = engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")["token"]
    clock.advance(121)
    assert engine.list_invoices(token) == {"status": "UNAUTHENTICATED"}


def test_foreign_invoice_is_uniform_not_found():
    engine, _ = make_engine()
    for phone, inv in (("+989120000001", "inv-a1"), ("+989120000002", "inv-b1")):
        engine.register_invoice(
            inv, store_id="store-1", store_name="TEST Store 1",
            display_number=7, phone=phone, payment_status="paid")
        engine.notification_sent(phone, inv)
    challenge = engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["challenge_id"]
    token = engine.verify_code(challenge, "000000", device="d1", ip="192.0.2.1")["token"]
    assert engine.invoice_detail(token, "store-1", "inv-b1") == {"status": "NOT_FOUND"}


# ---------------------------------------------------------------------------
# policy validation and configurability (§5 "all values configurable")
# ---------------------------------------------------------------------------

def test_policy_rejects_non_positive_limits():
    with pytest.raises(ValueError):
        OtpPolicy(codes_per_notification=0)
    with pytest.raises(ValueError):
        OtpPolicy(wrong_entries_lock=0)


def test_policy_values_are_configurable():
    engine, _ = make_engine(codes_per_notification=1, wrong_entries_lock=1)
    engine.register_invoice(
        "inv-a1", store_id="store-1", store_name="TEST Store 1",
        display_number=7, phone="+989120000001", payment_status="paid")
    engine.notification_sent("+989120000001", "inv-a1")
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1")["status"] == "OTP_SENT"
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1") == GENERIC_REPLY
    challenge = "ch-1"
    assert engine.verify_code(challenge, "999999", device="d1", ip="192.0.2.1")["status"] == "INVALID"
    assert engine.request_code("+989120000001", device="d1", ip="192.0.2.1") == GENERIC_REPLY


# ---------------------------------------------------------------------------
# the parity vectors themselves
# ---------------------------------------------------------------------------

def test_vector_file_is_honestly_labelled_proposed():
    doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    assert "PROPOSED" in doc["status"]
    assert "PO-approved" in doc["status"]
    assert "GENERIC" in doc["harness_contract"]["http_mapping"]
    assert doc["harness_contract"]["security"]
    assert doc["schema_version"] == "kandoo.customer-otp-parity.v1"
    assert len(doc["scenarios"]) == 14


def test_parity_vectors_replay_green_on_the_reference():
    import replay_customer_otp_vectors as replay_mod

    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    assert replay_mod.replay_engine(vectors) == []
    assert replay_mod.main([]) == 0
