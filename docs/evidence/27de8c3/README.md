# E-74 re-score v2 — synthetic-family vacuity closer (PY-B T-002)

Generated 2026-12-10 on branch `arena/3cd16344-kandoo-digital-invoice` (code
commit `27de8c3`, evidence commit = the commit adding this directory), against
PR #44 whose T-001 evidence is `docs/evidence/aa4b195/`.

**Artifacts**

- `e74-rescore-v2.json` — the report (`e74.two-raster-rescore.v2`), produced by
  `PYTHONPATH=src:scripts .venv/bin/python scripts/run_e74_rescore.py --output docs/evidence/27de8c3/e74-rescore-v2.json`.
- Everything about the synthetic family and lane-synthetic-01 is
  SYNTHETIC/FICTIONAL (Manager Ruling 3). Nothing here is a real-world
  accuracy claim.

## What T-002 asked and what this shows

T-001 recorded the gate as **NOT MET (vacuous at zero coverage)**: 0 EXTRACTED
of 14 scoreable fields across the two fixed rasters, so "EXTRACTED-but-wrong =
0" measured nothing. T-002 closes that vacuity with additional synthetic
fixtures so the gate is measured at real extraction coverage.

**Result: the gate is now measured and passes on a never-trained-on holdout —
9 scoreable, 9 EXTRACTED, 9 correct, 0 EXTRACTED-but-wrong, 0 REVIEW
(`pipeline_status = AUTO_CANDIDATE`, leakage guard on).** The combined verdict
is `PASS` and is explicitly scoped by `coverage_by_raster`:

| raster | scoreable | EXTRACTED | correct | wrong | REVIEW | raw matches | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| invoice-34.png (R-009 labels) | 5 | 0 | 0 | 0 | 5 | 4/5 | NOT MET (vacuous) — unchanged |
| lane-synthetic-01.png | 9 | 0 | 0 | 0 | 9 | 0/9 | NOT MET (vacuous) — unchanged |
| e74-holdout-1.png (arm holdout) | 9 | 9 | 9 | 0 | 0 | 9/9 | PASS |

The two fixed real-layout rasters keep their honest per-raster verdicts: this
evidence does **not** claim their gaps are solved (font-transfer lane bank,
frozen-threshold margins on those fonts, and the R-009 arithmetic gap remain
open). Never claim MET without real coverage: the only MET-scoped claim here
is the synthetic-family holdout row.

## Fixture design (independently generated; no leakage)

Four pages rendered at runtime by `scripts/run_e74_rescore.py`
(`SYNTHETIC_FAMILY_PAGES` + `render_family_page`), E-03-style layout with
frozen geometry from `synthetic_thermal_invoice._page_layout`:

- 3 train pages (`e74-train-1/2/3`) + 1 holdout (`e74-holdout-1`), distinct
  item names per page. Values are exact by construction; each page's four line
  totals sum exactly to its payable. The holdout page is **never** training
  data: the glyph bank is built from the three train pages only
  (`build_synthetic_glyph_bank`), and extraction runs with
  `extract_pipeline_v0(..., evaluation=True)` (hard leakage guard).
- Train pages cover every controlled glyph the holdout uses (asserted in
  `tests/test_e74_rescore.py::test_family_roles_cover_all_glyphs_and_keep_holdout_untrained`).
- Every amount uses distinct comma blocks (e.g. `۴,۳۲۱,۰۹۸`, never
  `۱۲,۰۰۰,۰۰۰`): `detect_payable_bbox` returns None when two candidate clusters
  have near-equal widths, which repeated identical comma blocks provoke. The
  earlier E-20-style value `۱۲,۰۰۰,۰۰۰` provably broke payable detection.
- No glyph bitmaps are copied from any scoring raster; train rasters are never
  scoring data; the holdout is never templates.

## Findings recorded along the way

1. **Frozen-threshold margin vs render size (the vacuity's root cause).** At
   the E-20 monospace default (18px numeric), the Persian digit pair `۲/۳`
   normalizes to classifier grids 0.091 apart — below the frozen
   `min_margin` 0.150 — so every `۲`/`۳` glyph is rejected as
   `ambiguous: margin 0.091 below 0.150`, the raw value shows `?`, the
   arithmetic gate fails, and rejected glyphs pollute the drift mean until the
   whole page reports "onboarding required". Measured at 21px the same pair
   sits at 0.164–0.229 and the frozen thresholds (accept 0.250 / margin 0.150 /
   confidence 60) accept it. The arm therefore renders numeric and payable
   cells at 21px (the E-20 default for proportional families); this is fixture
   typography, recorded in the report (`synthetic_family_arm.render`), and
   **no pipeline code, threshold, or template rule was changed** (thresholds
   are frozen; they were not tuned). Digit-pair margins are non-monotonic in
   size (24px measured 0.121 and fails), so 21px is a measured choice, not a
   "bigger is better" assumption.
2. **Scoring labels must be compared in normalized form.** The arm scores
   `normalize_numeric(raw)` against `normalize_numeric(label)`;
   comparing a Persian-digit label string against a normalized ASCII read
   mislabels correct reads as wrong (observed as a spurious 9/9
   "extracted-but-wrong" before the fix). Pinned by
   `test_labels_scored_by_the_arm_are_normalized_ascii`.
3. **Custom banks need a drift companion.** `_load_template_bank` keys the
   library by `sha256(bank bytes)` and `_resolve_drift_baseline_path` requires
   `<bank-stem>.drift.json`. The generic E-28 builder raises on synthetic 1-bit
   stress variants (`build_baseline`: "DR-1 measured no symbols ..."), so the
   arm calibrates bounds the clean-control-only way
   (`build_family_drift_baseline`: equal-weight per-page means over the train
   pages as clean controls, bound = max absolute deviation, strict `>`,
   unknown symbols fail closed; synthetic-only scope, stated in code).
   REJECTED glyphs stay in the drift mean by design
   (`aggregate_mean_distance_by_symbol`), so failed reads trigger drift — a
   conservative failure mode, not a scoring artifact.

## Reproduction and pinning

- Suite after this change: **2,164 passed** (`PYTHONPATH=src .venv/bin/python
  -m pytest`), including the 14 tests in `tests/test_e74_rescore.py` (fixture
  design, gate semantics, and the live non-vacuous holdout read).
- Re-run: `PYTHONPATH=src:scripts .venv/bin/python scripts/run_e74_rescore.py`
  prints the per-raster table above and the coverage map; `--output <path>`
  writes the JSON reproduced here.
