# E-74 — ORDER 17 two-raster score (PY-A re-score)

**Status: PARTIAL/NOT-PASS — the accuracy acceptance gate is NOT MET.** This re-score supersedes the earlier one-raster summary in this file. The extraction code evaluated is the unmodified `fc20f5858929f25288f6c8e1ddcf7717b91afd16` baseline on branch `arena/b264b596-kandoo-digital-invoice`.

## Denominator reconciliation — corrected status

The pipeline evaluated nine numeric fields on each raster: **0/9 EXTRACTED on invoice 34 and 0/9 on `lane-synthetic-01`**, with all nine fields in `REVIEW` and zero `Missing` on each. Pipeline coverage is therefore `0/9` per raster (`0/18` combined). Accuracy eligibility is a separate denominator: four invoice-34 labels conflict with the independent reference and remain unscored, leaving five invoice-34 fields plus all nine synthetic fields eligible for comparison (`0/5` and `0/9`, or `0/14` scoreable fields overall). The earlier invoice-34 `REVIEW=5` count was limited to that scoreable subset and did not describe all pipeline statuses; the corrected full-field `REVIEW` count is nine. These denominators describe different scopes, not competing results. `EXTRACTED-but-wrong=0` on each raster is vacuous because no field was extracted; it is not a pass.

## Capture, recognition, and generalization diagnosis

- **Capture envelope vs. OCR:** E-73 fixtures exercise folder validation, fail-closed `REVIEW` routing, and picture-only evidence. Unsafe/blocked synthetic captures do not invoke numeric extraction; their evidence correctly records `extracted_but_wrong=null` (`NOT_SCORED`). This verifies intake behavior, not recognition accuracy or generalization.
- **Invoice 34:** the onboarding bank's raw candidates matched 4/5 independently confirmed numeric labels, but DR-1 fails closed because the non-holdout onboarding corpus does not cover this ESC/POS print style. The only same-style rasters found in-repository are byte-identical to the invoice-34 scoring raster (SHA-256 `f02033ee…`); using them for training would leak the holdout. They were not used.
- **`lane-synthetic-01`:** its digit font differs from both the fixture fonts and E-41's bitmap font; glyph components were rejected above the `0.250` distance threshold. A same-generator training attempt (seed `420031`) also did not transfer. Its raw candidates match 0/9 exact-by-construction labels, while pipeline accepted extraction remains 0/9.

These findings explain the capture/recognition/generalization gap without changing labels or the evaluation set. E-70 remains separately blocked on eligible operator-confirmed first-invoice labels. No additional PO sample is requested, invoice-34 holdout labels are unchanged, and no retraining or threshold adjustment was performed.

## Scope, provenance, and leakage controls

- The scoring rasters are `samples/real-layout-fictional/invoice-34.png` (SHA-256 `f02033ee8ac274fd54546d4aa63516a99872517684c6904f27f894557c6c8cfb`) and `samples/real-layout-fictional/lane-synthetic-01/lane-synthetic-01.png` (SHA-256 `55acad10c41c9b5e7e4aee89fddedd93083f23e0ffec65eef059b1c452974d61`).
- The pinned `samples/real-layout-fictional/holdout-invoice-34/invoice_34.png` (SHA-256 `b92185fe1f028e215f54dbda25aaee3edfb6613661aaec53f0c1832e55346013`) was used only for an independent visual label check. It was not passed through the extraction pipeline, copied into the template bank, or used for training, fitting, calibration, or threshold changes.
- Both scoring rasters were run through `extract_pipeline_v0(..., evaluation=True)` against the existing default Glyph bank and drift baseline. The pipeline's source-path/SHA leakage guard remained enabled. Neither scoring raster was added to training data, and neither label source was edited. The synthetic label file remains SHA-256 `695cb4db0f1bf4cebe065460ed308b5ae6aa9074ce8d31d49f0e9186fea42405`.
- The synthetic labels passed local integrity checks for the fictional-only markers, four-line/nine-field structure, raster hash/dimensions/mode, and line-sum/payable arithmetic. This is not an OCR accuracy result; no formal JSON Schema is defined for this label format.
- No tag was created, moved, or deleted by this re-score.

## Independent invoice-34 reference read and label discrepancy

The holdout reference visually reads invoice number **34**, date **1405/08/16**, and **four** item rows. Its row values read:

| Row | Quantity read from reference | Line total read from reference (IRR) |
|---:|---:|---:|
| 1 | 2 | 12,626,262 |
| 2 | 6 | 12,156,156 |
| 3 | 2 | 12,525,252 |
| 4 | 7 | 12,743,759 |
| **Sum** |  | **50,051,429** |

The summary box reads total `50,051,429`, an explicit **`تخفیف` (invoice-level discount) of `503,639`**, and payable `49,547,790`. The discount row therefore accounts for the `503,639` difference; this is visible evidence, not an inferred discount. The original image's table and summary evidence is at `holdout-invoice-34/invoice_34.png`, source-pixel region approximately `(x=130..1060, y=900..2060)`; invoice number/date evidence is in `(x=130..1060, y=450..1000)`.

Invoice number, date, row count, row 1–3 quantities, row 3 total, and payable agree with the existing task labels. Four of the nine numeric labels do **not** agree with this independent reference read: row 1 total, row 2 total, row 4 quantity, and row 4 total. Per Decision 27, the existing invoice-34 labels are left untouched. Those four fields are **not scored** pending label reconciliation; they are not silently treated as model errors or as zero-error comparisons. The five uncontested numeric fields remain eligible for the score.

## Per-raster pipeline results

| Scoring raster | Expected numeric fields | Independently scoreable | Label conflicts excluded | EXTRACTED (pipeline) | Correct (scoreable) | EXTRACTED-but-wrong (scoreable) | REVIEW (all fields) | Missing | Pipeline coverage | Scoreable coverage | Exact accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Invoice 34 | 9 | 5 | 4 | 0 | 0 | 0 | 9 | 0 | 0/9 | 0/5 | N/A — no extracted fields |
| `lane-synthetic-01` | 9 | 9 | 0 | 0 | 0 | 0 | 9 | 0 | 0/9 | 0/9 | N/A — no extracted fields |

`EXTRACTED` is the pipeline result over all nine expected numeric fields; `Correct` and `EXTRACTED-but-wrong` are accuracy comparisons over independently scoreable labels only. All nine invoice-34 fields remained `REVIEW` (`onboarding required`), including the four conflicting fields excluded from scoring. The invoice-34 raw candidates matched 4/5 independently confirmed numeric labels; no candidate contributes to accepted extraction accuracy. The pipeline's internal arithmetic check passed on its own raw invoice-34 candidates, whose line sum and payable were both `49,547,706`; that does not override the reference read or the official labels. For `lane-synthetic-01`, all nine fields remained `REVIEW`; the raw candidates matched 0/9 exact-by-construction labels and the arithmetic check failed.

Across all **18 pipeline fields**, extraction coverage is **0/18**. Across the **14 independently scoreable fields** (5 invoice-34 + 9 synthetic), scoreable coverage is **0/14**. `EXTRACTED-but-wrong = 0` on each raster and overall is vacuous because there are no extracted fields; it is not a pass. The required E-74 accuracy gate is **NOT MET**. Four invoice-34 fields remain unscored due to the label/reference conflict. No automatic correction, threshold tuning, or model retraining was performed.

## Status

**E-74 PARTIAL/NOT-PASS — both scoring rasters were evaluated, but acceptance was not achieved.** Each raster had 0/9 fields extracted and 9/9 in `REVIEW` (0/18 pipeline coverage combined). Accuracy eligibility remains 0/5 for invoice 34 plus 0/9 for the synthetic sample because four invoice-34 label conflicts are unscored. The invoice-34 reference resolves the subtotal/payable gap as a printed invoice-level discount, while exposing those four conflicting line-item labels; they remain unchanged under Decision 27. `EXTRACTED-but-wrong=0` is vacuous, not a pass. The current report should be read together with the existing labels in `TASKS/PY-T2.md`; it does not replace or edit them.
