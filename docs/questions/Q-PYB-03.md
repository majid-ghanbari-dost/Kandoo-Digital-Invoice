> **SUPERSEDING STATUS NOTE — 2026-12-01:** The old “missing owner input” status below is superseded for the E-74 sample requirement by MANAGER RULING 3 in `TASKS/PY-T3.md` (2026-11-27), which records the PO's explicit override authorizing the lane to generate a clearly labeled synthetic companion sample. That sample already exists at `samples/real-layout-fictional/lane-synthetic-01/`. Do not request another PO sample for E-74. Do not alter invoice-34 holdout labels. The corrected E-74 result is **0/9 EXTRACTED on each raster**, with 9/9 `REVIEW` and 0 `Missing` on each (0/18 pipeline coverage combined). This differs from the accuracy denominator: four disputed invoice-34 labels remain unscored, so scoreable coverage is 0/5 on invoice 34 plus 0/9 on the synthetic raster (0/14). The older invoice-34 0/5 figure is the scoreable subset, not a competing pipeline denominator. `EXTRACTED-but-wrong=0` is vacuous because there were no extractions; E-74 remains PARTIAL/NOT-PASS. Q-PYA-01's separate E-70 blocker (eligible operator-confirmed first-invoice labels) remains distinct.

---

# Q-PYB-03 — E-74 gate needs same-style labeled samples or a gate-scoping ruling (missing owner input)

**From:** PY-B (session `arena/28db2ba2-kandoo-digital-invoice`), 2026-11-29 — never-idle pickup of the shared PY-A/PY-B section item 1 while PY-A had no live session (PM-36; PM-32 path-owner review requested).
**Item:** `docs/BACKLOG.md` PY-A/PY-B #1 — "E-74 re-score on both rasters … EXTRACTED-but-wrong = 0".
**Status:** BLOCKED on owner/PM input (R-condition: missing owner input). Technical loop is now complete and diagnosed; the gate cannot become non-vacuous with the currently available labeled corpora.

## What was completed (2026-11-29)

1. **E-70 provenance bug FIXED** (`src/image_extraction_adapter/operator_training.py` + `tests/test_e70_bank_provenance.py`): `onboard learn` banks carried `provenance: []`, so `extract_pipeline_v0(..., evaluation=True)` refused them with `TemplateProvenanceError: evaluation requires template provenance; no source images were recorded`. Trained banks now record every reviewed capture page (`image` + `sha256`); the leakage guard still refuses training images as evaluation images.
2. **E-70 → E-74 loop runs end-to-end** (onboard from fixtures 29/31/32/33 with labels.json confirmations → local Glyph bank → E-28 drift baseline → re-score both rasters).

## Why the gate stays NOT MET (honest numbers)

| Raster | Coverage (EXTRACTED/scoreable) | EXTRACTED-but-wrong | Diagnosis |
|---|---:|---:|---|
| invoice-34 | 0/5 | 0 | Onboarded bank reads 4/5 confirmed labels raw-correct, but DR-1 correctly fails closed: invoice-34's ESC/POS print style is not in any onboarding corpus. The only same-style rasters in the repo (`Job_2…/*_ESC_POS_RASTER.png`) are **byte-identical to `invoice-34.png`** (sha256 `f02033ee…`) — training on them is leakage. |
| lane-synthetic-01 | 0/9 | 0 | Its digit font matches neither the fixture fonts nor the E-41 generator's bitmap font (all glyph components rejected at distance > 0.250); even same-generator training (train-seed 420031) does not transfer. |

`EXTRACTED-but-wrong = 0` therefore remains **vacuous (0/14)** — not a pass, per PY-A's PR #18 reading.

## Input needed (choose one)

1. **Same-style labeled samples**: operator-labeled non-holdout invoices in invoice-34's print style (and/or a companion set in lane-synthetic-01's font) so E-70 can onboard those styles without leakage — preferred, keeps the gate as written; or
2. **Gate-scoping ruling**: accept `EXTRACTED-but-wrong = 0` per-style *after* same-style onboarding (E-42's synthetic protocol already demonstrates this at samples=8 wrong=0), and score the two rasters as style-holdouts only when their styles have a corpus; or
3. **Label reconciliation first**: the four disputed invoice-34 labels (rows 1/2 totals, row-4 qty/total — see `docs/reports/e74-order17.md`) must be reconciled against the reference image before any full-9 scoring is meaningful.

*(Staged in the working repo per Q-PYB-01: PY-B's token cannot write to `Kandoo` main. Apply verbatim to `Kandoo:docs/questions/Q-PYB-03.md` when write access exists.)*
