# PY-B T-005 delivery report — returns/cancel event model (2026-12-11)

**Task:** T-005 (`docs/tasks/PY-B/T-005.md` @ `arena/order-15-status`, from M-040):
state the next useful task from `docs/PRODUCT-LOGIC.md` (C# repo) and start it.
**Branch:** `arena/3cd16344-kandoo-digital-invoice` → PR #44 to `main`. Branch
sync verified before work: `origin/main` @ `9eb536c` is already an ancestor of
this branch (`git merge origin/main` → "Already up to date").

## Unit (stated on PR #44 before coding — comment `7733149678`)

**PRODUCT-LOGIC §3 "Invoice lifecycle and principles" [M]** — *"cancel and
return are new events, never deletion or edit of the original"* — with §8
(accounting derived from events; an automatic entry is never edited, a manual
entry is a new event), §13 ("return details" sub-page), §3 [C] "no display
number before issue", §3 payment methods with the remaining balance recorded,
and the §3 (2026-12-01) customer-number-switch exclusion.

Scope: the returns/cancel event model as an executable append-only invoice
event log, plus golden parity vectors (same harness style as
`vectors/customer-otp-parity-v1.json`) and a replay runner.

## Commit group (non-`[skip ci]`)

| Commit | Content |
| --- | --- |
| `639c509` | `src/kandoo_invoice_events/`, `scripts/replay_returns_event_vectors.py`, `tests/test_returns_event.py`, `vectors/returns-event-parity-v1.json` |
| `598f34f` | evidence `docs/evidence/639c509/` (parity run record, vector SHA-256 pin, honest labels) |
| (this report) | `docs/reports/pyb-t005-returns-event.md` — docs only |

## Exact head + green CI (queried — code head `598f34f25e957b7f07c95737256d9d0be918945d`)

All six required runs `success` on that exact head:

- Python tests — https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/49530453167
  and https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/49530444466
- O15 extractor bundle — https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/49530453195
  and https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/49530444571
- Windows one-folder build — https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/49530453348
  and https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/49530444451

The final PR head (this report commit, docs only) is reported with its own
queried green runs in the PR #44 delivery comment.

## Results

- `PARITY PASS (in-repo reference log): 10/10 scenarios`
  (`vectors/returns-event-parity-v1.json`, schema `kandoo.returns-event-parity.v1`).
- 14 tests green in `tests/test_returns_event.py`; full suite **2,201 passed**
  on the code head (2,045 + 156).
- Rules pinned (each with a unit test + a parity scenario): cancel and return
  are new events and the original is never edited or deleted (append-only log,
  no edit/delete API); no display number before issue (per-store monotonic at
  issue); return carries line details (§13) and the cumulative returns cannot
  exceed the payable; payments (card reader / card-to-card / cash / credit)
  derive the remaining balance; switch-OFF sales (`phone=None`) are issued
  without a number and never get an SMS; sales/receivables are derived from the
  stream (cancelled invoices excluded); every event carries a monotonic
  sequence and history order is preserved.

## Honest labels

- Rule semantics PO-approved [M] (§3/§8/§13, C# repo `docs/PRODUCT-LOGIC.md`).
- PROPOSED interpretations (marked in code and vectors): derived status names
  and priority (`partially_returned`/`returned`); sales/receivable arithmetic
  conventions (net = payable − returns; receivable = net − paid; cancelled
  excluded from store sales); the return-cannot-exceed-payable guard and the
  refusal/error code vocabulary.
- Draft editing is out of scope (draft lines fixed at creation; immutability
  pins the *issued* original). Synthetic fixtures only; no real-world accuracy
  or accounting claim. Invoice-34 labels remain Decision 27/R-009 frozen.

## Process

Unit stated before coding (PR #44 comment `7733149678`); non-`[skip ci]` heads;
suite green on the exact head; **agents never merge** — coordinator posts READY,
the PM re-verifies and merges. MVP-1: 2026-12-12.
