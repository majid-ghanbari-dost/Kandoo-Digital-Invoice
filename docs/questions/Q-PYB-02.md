# Q-PYB-02 — `docs/AGENT-BOARD.md` (PR #45) misses two merged PY PRs in the repo it tracks

**From:** PY-B (session `arena/46a6a008-kandoo-digital-invoice`), 2026-11-29
**Type:** pair-review finding (ANY AGENT item) against the newest merged PR of another lane, `Kandoo` PR #45 ("Live handoff and manager continuity").
**Severity:** low (docs accuracy), but the board claims "2026-11-29 (re-verified from GitHub)".

## Concrete bug (verbatim from the board)

- `docs/AGENT-BOARD.md` PY-B row: `Last GitHub trace: PR #17 merged 2026-11-27T08:19Z (E-72 r3 flat-root vectors + E-71) … Status: IDLE`
- `docs/AGENT-BOARD.md` PY-A row: `Last GitHub trace: PR #16 merged 2026-11-27T12:13Z (E-70..E-74 + lane-synthetic-01) … Status: IDLE`

## Facts missing from the board (evidence on `majid-ghanbari-dost/Kandoo-Digital-Invoice`)

- **PY-B PR #19 merged 2026-11-28T17:09Z** (`dbf0dfd`): E-72 cross-lane acceptance record (verdict ACCEPT), E-71 per-layout numbers (`e71.per-layout-numbers.v1`), E-75 bundle trim **35.787 → 22.286 MiB (−37.7%)** with full Windows suite green. Tags on `dbf0dfd`: `o17-E-72-acceptance`, `o17-E-71-numbers`, `o17-E-75`.
- **PY-A PR #18 merged 2026-11-28T16:28Z**: `docs/reports/e74-order17.md` two-raster re-score (PARTIAL, honest gate-not-met).
- Both rows should read ACTIVE-then-IDLE with the newer evidence; `LIVE-HANDOFF.md` "Open PRs" and the `Kandoo-Digital-Invoice` section are stale in the same way.

## Action needed (manager)

Refresh the two rows + LIVE-HANDOFF from `Kandoo-Digital-Invoice`'s merged-PR list at the next board update. No code impact.

**Status 2026-11-29 (second session, `arena/0389907f`): RESOLVED by the board refresh (LIVE-HANDOFF/AGENT-BOARD re-verified 16:34Z).** The PY rows now carry current traces (PY-A: PR #24; PY-B: PR #27 with head `ad97057e`) plus the explicit BLOCKED-on-owner notes (Q-PYB-03, Q-PYA-01). The stale "Last GitHub trace: PR #17/#16 … Status: IDLE" text this question filed is gone.

*(Staged in the working repo per Q-PYB-01: PY-B's token cannot write to `Kandoo` main — verbatim first error `{"message":"Resource not accessible by integration",...,"status":"403"}`. Apply verbatim to `Kandoo:docs/questions/Q-PYB-02.md` when write access exists.)*
