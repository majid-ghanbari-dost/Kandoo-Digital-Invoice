#!/usr/bin/env python3
"""E-74 two-raster re-score — PY-B task T-001 (dispatch 2026-12-09).

Re-scores the two fixed E-74 rasters on the current code base under the
established ORDER-17 methodology and reports per-raster/per-field counts
against the EXTRACTED-but-wrong = 0 gate:

- Scoring rasters (NEVER trained on; ``evaluation=True`` keeps the pipeline's
  hard leakage guard enabled):
  - ``samples/real-layout-fictional/invoice-34.png`` — the holdout (R-009).
  - ``samples/real-layout-fictional/lane-synthetic-01/lane-synthetic-01.png``
    — the lane's synthetic companion (Manager Ruling 3).
- Labels: invoice-34 = the corrected R-009 truth table in ``TASKS/PY-T2.md``
  (four line rows + payable). Per Decision 27 the four fields that conflict
  with the independent reference read are NOT scored and the labels are not
  edited. lane-synthetic-01 = ``self-labels.synthetic.json`` (exact by
  construction).
- A numeric field counts as EXTRACTED only when the pipeline emits an accepted
  cell for it; REVIEW/missing fields are never silently counted as extracted.
  EXTRACTED-but-wrong = 0 is a HARD gate that is reported as NOT MET (vacuous)
  at zero extraction coverage — a vacuous zero is not a pass.

Everything about lane-synthetic-01 is SYNTHETIC/FICTIONAL (labelled on-image
and in its self-labels). This report makes no claim about real-world accuracy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]

from image_extraction_adapter.pipeline_v0 import extract_pipeline_v0  # noqa: E402

SCHEMA_VERSION = "e74.two-raster-rescore.v1"

INVOICE34_PATH = ROOT / "samples" / "real-layout-fictional" / "invoice-34.png"
SYNTHETIC_PATH = (
    ROOT / "samples" / "real-layout-fictional" / "lane-synthetic-01" / "lane-synthetic-01.png"
)
SYNTHETIC_LABELS_PATH = SYNTHETIC_PATH.parent / "self-labels.synthetic.json"

# Pinned fixture hashes (regression guards — a changed raster invalidates the score).
INVOICE34_SHA256 = "f02033ee8ac274fd54546d4aa63516a99872517684c6904f27f894557c6c8cfb"
SYNTHETIC_SHA256 = "55acad10c41c9b5e7e4aee89fddedd93083f23e0ffec65eef059b1c452974d61"
SYNTHETIC_LABELS_SHA256 = "695cb4db0f1bf4cebe065460ed308b5ae6aa9074ce8d31d49f0e9186fea42405"

# Invoice-34 numeric truth, corrected per PO ruling R-009 (TASKS/PY-T2.md).
# The four fields disputed against the independent reference read (ORDER-17
# report, Decision 27) are carried but NOT scored.
INVOICE34_LABELS: dict[str, str] = {
    "line.0.quantity": "2",
    "line.0.total": "12926922",
    "line.1.quantity": "6",
    "line.1.total": "12159159",
    "line.2.quantity": "2",
    "line.2.total": "12525252",
    "line.3.quantity": "9",
    "line.3.total": "12440096",
    "invoice.payable": "49547790",
}
INVOICE34_DISPUTED: frozenset[str] = frozenset(
    {"line.0.total", "line.1.total", "line.3.quantity", "line.3.total"}
)

_PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
_ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def normalize_numeric(raw: str) -> str:
    """Canonical ASCII form for numeric comparison: Persian/Arabic digits, no separators."""
    out: list[str] = []
    for ch in raw:
        if ch in _PERSIAN_DIGITS:
            out.append(str(_PERSIAN_DIGITS.index(ch)))
        elif ch in _ARABIC_DIGITS:
            out.append(str(_ARABIC_DIGITS.index(ch)))
        elif ch.isdigit() and ch.isascii():
            out.append(ch)
        elif ch in {",", "،", " ", "\u200c", "\u200f", "\u200e"}:
            continue
        else:
            out.append(ch)
    return "".join(out)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_synthetic_labels() -> dict[str, str]:
    data = json.loads(SYNTHETIC_LABELS_PATH.read_bytes().decode("utf-8"))
    labels: dict[str, str] = {}
    for index, item in enumerate(data["line_items"]):
        labels[f"line.{index}.quantity"] = str(item["quantity"]["value"])
        labels[f"line.{index}.total"] = str(item["line_total_rial"]["value"])
    labels["invoice.payable"] = str(data["payable_rial"]["value"])
    return labels


def verify_fixture_hashes() -> None:
    """Fail loudly if a scoring raster or the synthetic label file changed."""
    checks = (
        (INVOICE34_PATH, INVOICE34_SHA256),
        (SYNTHETIC_PATH, SYNTHETIC_SHA256),
        (SYNTHETIC_LABELS_PATH, SYNTHETIC_LABELS_SHA256),
    )
    for path, expected in checks:
        actual = _sha256(path)
        if actual != expected:
            raise RuntimeError(
                f"fixture hash mismatch for {path.relative_to(ROOT)}: "
                f"expected {expected}, got {actual}"
            )


def score_raster(
    raster: Path,
    labels: dict[str, str],
    *,
    scoreable: set[str],
    not_scored: dict[str, str],
) -> dict[str, Any]:
    """Run one strict evaluation pass and score accepted fields against labels."""
    result = extract_pipeline_v0(raster, evaluation=True)

    # Group emitted cells by field (a field may get several preprocessing variants).
    best: dict[str, Any] = {}
    for cell in result.cell_results:
        current = best.get(cell.field_name)
        if current is None or (current.status != "EXTRACTED" and cell.status == "EXTRACTED"):
            best[cell.field_name] = cell

    attention_reasons = {a.field: a.reason for a in result.attention_cells}

    rows: list[dict[str, Any]] = []
    counts = {"extracted": 0, "correct": 0, "extracted_but_wrong": 0, "review": 0, "missing": 0}
    candidate_matches = 0
    for field in sorted(labels):
        label = labels[field]
        cell = best.get(field)
        raw = cell.raw_value if cell is not None else None
        normalized = normalize_numeric(raw) if raw is not None else None
        candidate_match = normalized == label if normalized is not None else False
        if field in scoreable and candidate_match:
            candidate_matches += 1
        if cell is not None and cell.status == "EXTRACTED":
            classification = "EXTRACTED" if candidate_match else "EXTRACTED-but-wrong"
            if field in scoreable:
                counts["extracted"] += 1
                if candidate_match:
                    counts["correct"] += 1
                else:
                    counts["extracted_but_wrong"] += 1
        elif cell is not None:
            classification = "REVIEW"
            if field in scoreable:
                counts["review"] += 1
        else:
            classification = "MISSING"
            if field in scoreable:
                counts["missing"] += 1
        rows.append({
            "field": field,
            "label": label,
            "scoreable": field in scoreable,
            "not_scored_reason": not_scored.get(field),
            "raw_candidate": raw,
            "normalized_candidate": normalized,
            "raw_candidate_matches_label": candidate_match,
            "classification": classification,
            "cell_status": cell.status if cell is not None else None,
            "reason": (cell.reason if cell is not None else attention_reasons.get(field)),
        })

    if counts["correct"] + counts["extracted_but_wrong"] != counts["extracted"]:
        raise RuntimeError(f"counts do not reconcile for {raster.name}")
    if counts["extracted"] + counts["review"] + counts["missing"] != len(scoreable):
        raise RuntimeError(f"scoreable coverage does not reconcile for {raster.name}")

    gate = _gate_verdict(counts["extracted_but_wrong"], counts["extracted"])
    drift = result.glyph_drift or {}
    return {
        "raster": str(raster.relative_to(ROOT)),
        "raster_sha256": _sha256(raster),
        "synthetic": raster == SYNTHETIC_PATH,
        "pipeline_status": result.status,
        "pipeline_reason": result.reason,
        "layout": {
            "status": result.layout_status,
            "row_count": result.row_count,
        },
        "expected_fields": len(labels),
        "scoreable_fields": len(scoreable),
        "not_scored_fields": {field: not_scored[field] for field in sorted(not_scored)},
        "counts": counts,
        "raw_candidate_matches_on_scoreable": candidate_matches,
        "arithmetic_gate": result.arithmetic_gate,
        "glyph_drift": {
            "status": drift.get("status"),
            "reason": drift.get("reason"),
            "triggered_symbols": drift.get("triggered_symbols"),
            "mean_distance_by_symbol": drift.get("mean_distance_by_symbol"),
        },
        "gate": gate,
        "fields": rows,
    }


def _gate_verdict(wrong: int, extracted: int) -> dict[str, Any]:
    if wrong > 0:
        result = "FAIL"
        note = "an accepted field disagrees with its label"
    elif extracted == 0:
        result = "NOT MET (vacuous at zero coverage)"
        note = "EXTRACTED-but-wrong = 0 holds only because nothing was extracted"
    else:
        result = "PASS"
        note = "accepted fields all match their labels"
    return {
        "name": "EXTRACTED-but-wrong = 0",
        "extracted_but_wrong": wrong,
        "extracted_fields": extracted,
        "result": result,
        "note": note,
    }


def collect_rescore() -> dict[str, Any]:
    verify_fixture_hashes()
    synthetic_labels = load_synthetic_labels()
    invoice34 = score_raster(
        INVOICE34_PATH,
        INVOICE34_LABELS,
        scoreable=set(INVOICE34_LABELS) - set(INVOICE34_DISPUTED),
        not_scored={field: "label conflict with independent reference read (Decision 27)"
                    for field in sorted(INVOICE34_DISPUTED)},
    )
    synthetic = score_raster(
        SYNTHETIC_PATH,
        synthetic_labels,
        scoreable=set(synthetic_labels),
        not_scored={},
    )
    total_extracted = invoice34["counts"]["extracted"] + synthetic["counts"]["extracted"]
    total_wrong = (
        invoice34["counts"]["extracted_but_wrong"] + synthetic["counts"]["extracted_but_wrong"]
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "task": "PY-B T-001 (dispatch 2026-12-09) — E-74 re-score on both rasters",
        "methodology": (
            "strict ORDER-17 methodology: no scoring raster is training data; "
            "extract_pipeline_v0(..., evaluation=True) keeps the leakage guard on; "
            "default Glyph template bank + repository drift baseline; no threshold changes"
        ),
        "honesty_label": (
            "lane-synthetic-01 is SYNTHETIC/FICTIONAL (Manager Ruling 3); invoice-34 "
            "labels follow the corrected PO ruling R-009. These are extraction-gate "
            "mechanics numbers, not a real-world accuracy claim."
        ),
        "rasters": [invoice34, synthetic],
        "combined_gate": _gate_verdict(total_wrong, total_extracted),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=None, help="write the rescore JSON here")
    args = parser.parse_args(argv)

    report = collect_rescore()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )

    print(f"E-74 two-raster re-score ({report['schema_version']}):")
    for raster in report["rasters"]:
        counts = raster["counts"]
        print(
            f"  {raster['raster']}: layout={raster['layout']['status']}/{raster['layout']['row_count']}rows "
            f"scoreable={raster['scoreable_fields']} EXTRACTED={counts['extracted']} "
            f"correct={counts['correct']} EXTRACTED-but-wrong={counts['extracted_but_wrong']} "
            f"REVIEW={counts['review']} MISSING={counts['missing']} "
            f"raw-candidate-matches={raster['raw_candidate_matches_on_scoreable']} "
            f"gate={raster['gate']['result']}"
        )
        for field in raster["fields"]:
            if field["classification"] == "EXTRACTED-but-wrong":
                print(f"    WRONG: {field['field']} label={field['label']} got={field['normalized_candidate']}")
    combined = report["combined_gate"]
    print(f"combined gate: {combined['name']} -> {combined['result']} ({combined['note']})")
    print("honesty: synthetic companion + R-009 labels; not a real-world accuracy claim")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
