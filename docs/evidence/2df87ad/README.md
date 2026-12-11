# docs/evidence/2df87ad — PY-B T-005: customer-link pairing + OTP path (executable §5 reference + parity vectors)

**Unit** (stated on PR #44 before coding, comment `7615651891`; from M-040's candidate
themes): **PRODUCT-LOGIC §5 "Customers, OTP and SMS rules [M]"** (C# repo
`docs/PRODUCT-LOGIC.md`, with §2's fixed-link SMS flow and §3's customer-number-switch
exclusion) — the customer-link pairing and OTP path as an executable rules reference,
delivered with golden parity vectors and a replay runner so the PHP customer API
(C-AND-CUST/PHP-B) and the C# endpoints can prove parity before MVP-1 (2026-12-12).

## What was delivered

- `src/kandoo_customer_otp/` — `CustomerOtpEngine` + `OtpPolicy`: a deterministic,
  clock-injected state machine pinning every §5 rule and the pairing outcome.
- `vectors/customer-otp-parity-v1.json` — **14 golden parity scenarios**
  (schema `kandoo.customer-otp-parity.v1`; harness-contract style of the frozen
  `docs/sync-protocol-test-vectors.json`; wire vocabulary mirrors the PROPOSED
  `docs/vectors/customer-api-v1-2-proposed.json`). SHA-256: see `vectors-sha256.txt`.
- `scripts/replay_customer_otp_vectors.py` — replay runner: in-repo reference mode
  (CI-pinned) and `--base-url` mode for live implementations over the PROPOSED
  customer-API mapping (surface=http steps; engine steps are arrange fixtures).
- `tests/test_customer_otp.py` — 19 tests: one pin per §5 rule, the
  single-generic-reply property, the §3 exclusion, policy configurability,
  badge/banner transitions, and the parity loop (vectors replay green on the
  reference and via the runner CLI).
- `parity-run.txt` — the recorded replay: `PARITY PASS (in-repo reference
  engine): 14/14 scenarios`.

## Rule → pin map (all PO-approved [M] unless noted)

| PRODUCT-LOGIC rule | Where pinned |
| --- | --- |
| §5 code request only if the number has ≥ 1 invoice; otherwise no SMS and a generic reply | `test_request_gate_requires_an_invoice_and_replies_generically`, vector `request-gate-no-invoice` |
| §5 two verification codes per invoice-notification SMS; PO counter reset after support contact | `test_two_codes_per_notification_and_po_reset`, `test_notification_grants_another_two_codes`, vectors `two-codes-per-notification`, `wrong-entries-lock/…reset` |
| §5 3 wrong entries lock | `test_three_wrong_entries_lock_and_reset_releases`, vector `wrong-entries-lock` |
| §5 one device ≤ 3 different numbers/day (attempts count even without invoices) | `test_device_daily_number_budget_counts_every_attempt`, vector `device-number-budget` |
| §5 per-IP limits (configurable windows) | `test_per_ip_limit_is_configurable_and_window_rolls`, vector `per-ip-limit` |
| §5 verified device is remembered | `test_verified_device_is_remembered_without_invented_privileges`, vector `verified-device-remembered` (state only — §5 specifies no privilege for it and none is invented) |
| §5 all values configurable | `test_policy_values_are_configurable`, `test_policy_rejects_non_positive_limits`, per-scenario `policy_overrides` |
| §2 one fixed SMS link; no invoice identity before OTP | `test_fixed_link_exposes_no_invoice_identity`, vector `fixed-link-has-no-invoice-identity` |
| §5 pairing outcome: invoices of the number grouped by store, badges (paid / balance due / new), "new invoice from <store>" banner | `test_list_groups_by_store_with_badges_and_new_banner`, vector `pairing-list-grouped-with-badges` |
| §3 (2026-12-01) switch-OFF sale: no digital invoice, no SMS, never visible in the customer app | `test_switch_off_sale_gets_no_digital_invoice_no_sms_and_no_customer_visibility`, vector `no-number-switch-exclusion` |
| Uniform refusal/404 semantics (no existence leaks) | `test_every_refusal_is_the_same_generic_reply`, `test_foreign_invoice_is_uniform_not_found` |

## Honest labels (read before citing any number here)

- The **rule semantics are PO-approved** (PRODUCT-LOGIC §5/§2/§3 [M], C# repo).
- The **wire vocabulary is PROPOSED, not an accepted contract**: it mirrors
  `docs/vectors/customer-api-v1-2-proposed.json` ("PROPOSED — not an accepted
  contract") and the throttle-vector client obligations. The `GENERIC` refusal
  wire mapping (200 `{"status": "GENERIC"}`) is proposed in the vector file —
  the required property (one identical reply for every refusal reason, no SMS)
  is §5; its wire name/shape awaits the customer-API acceptance (C-AND-CUST/PHP-B).
- Two documented **interpretations** (marked PROPOSED in code and vectors):
  (1) the "new" badge transition — an invoice is "new" until opened in
  `invoice_detail` (§5 states the badges/banner but no transition); (2) the PO
  admin counter reset also clears the wrong-entry lock (§5 names one admin
  reset; the lock-release path is otherwise unspecified).
- The **remembered-device privilege is unspecified** in §5: the reference exposes
  the remembered state and invents no behavior for it.
- SMS wording/patterns ([?], §11) are out of scope; codes/tokens/phones here are
  synthetic fixtures and must never be accepted by production configuration.
- Nothing here is a real-world accuracy or security claim.

## Reproduce

```
python3 -m venv .venv
.venv/bin/pip install -r requirements-extractor-dev.txt
PYTHONPATH=src .venv/bin/python scripts/replay_customer_otp_vectors.py    # PARITY PASS 14/14
.venv/bin/python -m pytest tests/test_customer_otp.py -q                  # 19 passed
# against a live customer-API implementation:
PYTHONPATH=src .venv/bin/python scripts/replay_customer_otp_vectors.py --base-url http://<host>
```
