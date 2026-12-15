# docs/evidence/639c509 — PY-B T-005 (2026-12-11): returns/cancel event model

**Unit** (stated on PR #44 before coding, comment `7733149678`): PRODUCT-LOGIC §3
"Invoice lifecycle and principles" [M] — *"cancel and return are new events,
never deletion or edit of the original"* — with §8 (accounting derived from
events; automatic entries never edited, manual entries are new events),
§13 ("return details" sub-page), §3 [C] "no display number before issue", and
the §3 (2026-12-01) customer-number-switch exclusion.

## Delivered

- `src/kandoo_invoice_events/` — `InvoiceEventLog`: an append-only invoice
  event log with derived views. Issued invoices are immutable; cancel and
  return (with line details) are new events referencing the original; display
  numbers are assigned at issue (per store, monotonic); payments
  (card reader / card-to-card / cash / credit) derive the remaining balance;
  sales and receivables are recomputed from the stream, never stored.
- `vectors/returns-event-parity-v1.json` — 10 golden parity scenarios
  (schema `kandoo.returns-event-parity.v1`, harness-contract style of the
  frozen sync-protocol vectors; SHA-256 in `vectors-sha256.txt`).
- `scripts/replay_returns_event_vectors.py` — replay runner; recorded run:
  `PARITY PASS (in-repo reference log): 10/10 scenarios` (see `parity-run.txt`).
- `tests/test_returns_event.py` — 14 tests (one pin per rule, append-only
  immutability, derived-view determinism, vector honesty labels, replay loop).
- Full suite **2,201 passed** on the code head.

## Honest labels

- Rule semantics PO-approved [M] (§3/§8/§13, C# repo `docs/PRODUCT-LOGIC.md`).
- PROPOSED interpretations (marked in code and vectors): derived status names
  (`partially_returned`/`returned` and the status priority); sales/receivable
  arithmetic conventions (net = payable − returns; receivable = net − paid;
  cancelled invoices excluded from store sales); the guard "a sale cannot
  return more than it sold" and the refusal/error code vocabulary.
- Draft editing is out of scope (draft lines are fixed at creation in this
  reference; the immutability rule pins the *issued* original).
- Synthetic fixtures only; no real-world accuracy or accounting claim.

## Reproduce

```
PYTHONPATH=src .venv/bin/python scripts/replay_returns_event_vectors.py   # PARITY PASS 10/10
.venv/bin/python -m pytest tests/test_returns_event.py -q                 # 14 passed
```
