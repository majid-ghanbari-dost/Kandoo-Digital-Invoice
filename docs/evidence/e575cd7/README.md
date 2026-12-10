# docs/evidence/e575cd7 — PY-B T-004: lane-family train companion + leakage-guarded lane re-score

**Unit** (stated on PR #44 before coding, PRODUCT-LOGIC §3 "Never a silent mistake":
*EXTRACTED-but-wrong must be zero*): build the Manager-Ruling-3 same-family labelled
train companion for `lane-synthetic-01` (independent values and renders; the scoring
raster is never training data and no glyph bitmaps are copied from it) and re-score
`lane-synthetic-01` leakage-guarded so "EXTRACTED-but-wrong = 0" becomes a
**non-vacuous** measurement on that raster — or post the exact blocker and the
needed owner.

**Outcome:** the companion is built and the re-score ran leakage-guarded; the
raster stays **NOT MET (vacuous at zero coverage)** — coverage is unreachable at
the frozen thresholds for four *measured* reasons (below). `EXTRACTED-but-wrong = 0`
therefore remains vacuous on this raster and is never claimed otherwise. The
needed owner and decision options are recorded (blocker `needed-owner`).

## What was delivered

- `scripts/run_e74_rescore.py` (schema `e74.two-raster-rescore.v3`):
  - `LANE_FAMILY_PAGES` + `render_lane_family_page()` — an independently
    generated same-family labelled train companion (3 pages: فروشگاه ستاره
    کوچک / نگین خیال / باد صبا) in the lane print family: the frame/column/row
    geometry of `lane-synthetic-01`, antialiased grayscale numerics drawn with
    DejaVuSansMono-Bold, all values/labels/ids independently generated
    (digit-complete symbol set, distinct comma blocks, arithmetic-consistent
    sums), rendered across three print-variation configs
    (numeric 17/19/20 px × 2× supersampling × subpixel phases 0.0/0.6/0.3).
  - `build_lane_family_drift_baseline()` — **leave-one-out cross-config**
    drift calibration: every train page is read against a bank built from the
    *other* pages, so the per-symbol envelope covers the family's print
    variation (the scoring raster is never consulted; bounds stay fail-closed
    for glyphs outside the family).
  - `collect_lane_family_arm()` — builds the family bank + LOO baseline and
    re-scores `lane-synthetic-01` with `extract_pipeline_v0(..., evaluation=True)`
    (leakage guard on), recording honest counts, raw diagnostics, the drift
    record, and the blockers below.
- `tests/test_e74_rescore.py`: lane-family design lock (sums, divisibility,
  comma blocks, 12 distinct totals), the ۲/۳ **blocker pin** (the scoring
  raster's own glyph pair measures below the frozen margin), the LOO baseline's
  schema validity, and an arm smoke test asserting honest counts
  (`EXTRACTED-but-wrong = 0`, real raw diagnostics) — 18 tests green; full
  suite green on this head.

## Honest verdicts (this head)

| raster / arm | scoreable | EXTRACTED | correct | EXTRACTED-but-wrong | REVIEW | raw matches | gate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| invoice-34 (default bank) | 5 | 0 | 0 | 0 | 5 | 4/5 | NOT MET (vacuous) |
| lane-synthetic-01 (default bank) | 9 | 0 | 0 | 0 | 9 | 0/9 | NOT MET (vacuous) |
| synthetic-family holdout (T-002 arm) | 9 | **9** | 9 | **0** | 0 | 9/9 | **PASS** |
| lane-synthetic-01 (T-004 lane-family arm) | 9 | 0 | 0 | 0 | 9 | 1/9 | NOT MET (vacuous) |

Combined gate: `EXTRACTED-but-wrong = 0` → PASS, scoped
`coverage_by_raster = {invoice-34: 0, lane: 0, e74-holdout-1: 9}` — coverage is
real but scoped to the synthetic-family holdout arm only; the lane raster is
never claimed as covered.

## The measured blockers (lane-synthetic-01, all frozen-contract facts)

1. **margin-2-3 — bank-independent:** the scoring raster's own ۲/۳ glyph grids
   measure **0.0821** apart (grid distance + 2×geometry, per-glyph reference;
   within-class distance 0.0000), below the frozen `min_margin` 0.150. Every
   ۲/۳ glyph is rejected as ambiguous at ANY in-family bank. 6 of the 9
   scoreable fields contain ۲ or ۳ (payable, line.0.quantity, line.0.total,
   line.1.quantity, line.2.total, line.3.total) and are unconditionally
   blocked. Pinned by `test_lane_raster_23_pair_is_below_frozen_margin`.
2. **segmentation-98 — bank-independent:** line.1.total `۹۸۷,۰۰۰` — the ۹+۸
   pair merges into one wide component ("component too wide for one glyph") in
   every preprocessing variant.
3. **distance-floor:** the two remaining fields (line.2.quantity `۱`,
   line.3.quantity `۴`) need d1 ≤ 0.10 (frozen `min_confidence` 60 implies
   confidence = 100×(1 − d1/0.250)). The best cross-renderer d1 measured across
   all installed fonts × sizes 14–22 × subpixel phases × 1×/2× supersampling is
   **0.121** (bitmap 0.086 + 2×geometry 0.035) — the raw digit string is
   right (`۱`), but no configuration closes the gap. The strict classifier
   rejected `۲~۳` cleanly at 0.0821 (its margin test) and `۹~۸` as "too wide"
   — the checks did their job; nothing was accepted wrong.
4. **drift-envelope:** holdout per-symbol mean glyph distances run 0.10–0.41
   against train-calibrated LOO bounds ≤ 0.043, so `evaluate_glyph_drift` fails
   closed ("onboarding required") even where classification could pass.

**Needed owner / decision (recorded in the arm as blocker `needed-owner`):**
PO/PM — (a) a frozen-threshold policy ruling for low-resolution Persian digits
(`min_margin`/`min_confidence`), or (b) a higher-resolution/cleaner print
sample requirement for E-74 acceptance, or (c) an explicit re-scope accepting
lane-synthetic-01 as REVIEW-only evidence — which still satisfies PRODUCT-LOGIC
§3 "never a silent mistake": every uncertain value goes to the review queue
with a plain-language reason and nothing is accepted wrong.

## Leakage guard / method (ORDER-17, PM-33)

- No scoring raster is training data (leakage guard on for every read);
  no glyph bitmaps are copied from any scoring raster into templates.
- Train family = independent values + independently generated renders only.
  Drift calibration reads train pages only (leave-one-out); the holdout is
  never consulted.
- Thresholds untouched: accept distance 0.250, min margin 0.150, min
  confidence 60.
- `samples/real-layout-fictional/lane-synthetic-01/self-labels.synthetic.json`
  (`695cb4db…`) is the label source; invoice-34 labels are Decision 27/R-009
  frozen (`TASKS/PY-T2.md`), untouched.
- Honesty labels: the companion and lane-synthetic-01 are SYNTHETIC/FICTIONAL
  (Manager Ruling 3) — extraction-gate mechanics, not real-world accuracy.

## Reproduce

```
python3 -m venv .venv
.venv/bin/pip install -r requirements-extractor-dev.txt
PYTHONPATH=src:scripts .venv/bin/python scripts/run_e74_rescore.py --output e74-rescore-v3.json
.venv/bin/python -m pytest tests/test_e74_rescore.py -q   # 18 passed
```

Artifact: `e74-rescore-v3.json` (schema `e74.two-raster-rescore.v3`) — includes
`lane_family_arm` (render configs, train page SHAs, drift calibration note,
blockers with the needed owner) and `coverage_by_raster`.
