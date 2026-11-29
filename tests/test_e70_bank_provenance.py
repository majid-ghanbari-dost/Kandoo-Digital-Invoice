"""E-70 trained-bank provenance contract (PY-B never-idle pickup, PM-36).

The E-70 ``onboard learn`` flow must record reviewed capture pages as Glyph
template provenance (``image`` + ``sha256``) so that:

1. the trained bank is usable under ``extract_pipeline_v0(..., evaluation=True)``
   (which fails closed without provenance), and
2. any training page is still REFUSED as an evaluation image (leakage guard).

Path-owner note: E-70/E-74 are PY-A's paths (PM-32). This test and the paired
fix are a never-idle pickup while PY-A had no live session; path-owner review
is requested on the PR.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from image_extraction_adapter.capture_folder import extract_capture_folder
from image_extraction_adapter.operator_labels import build_operator_label_template
from image_extraction_adapter.operator_training import build_operator_training_report
from image_extraction_adapter.pipeline_v0 import (
    TemplateLeakageError,
    TemplateProvenanceError,
    assert_no_template_leakage,
    extract_pipeline_v0,
)
from image_extraction_adapter.review_evidence import ReviewPageSource, write_review_evidence
from e05_template_bank import LayoutObservation


def _fake_observation(image_path, *, source_id, image_width, image_height,
                      field_values, payable_bbox):
    assert image_path.is_file()
    return LayoutObservation(
        source_id=source_id,
        image_width=image_width,
        image_height=image_height,
        column_boundaries=(10, 80, 110, 260, 350),
        row_bands=((70, 110),),
        payable_bbox=payable_bbox,
        field_values=field_values,
    )


def _make_sample(tmp_path: Path, sample_id: str, value: str = "3"):
    capture_dir = tmp_path / f"capture-{sample_id}"
    capture_dir.mkdir()
    (capture_dir / "job.spl").write_bytes(b"SYNTHETIC E-70 provenance envelope\n")
    (capture_dir / "Report.txt").write_text(
        f"Spool job ID: synthetic-e70-{sample_id}\nPage count: 1\n", encoding="utf-8")
    image_path = capture_dir / "page1.png"
    image = Image.new("RGB", (360, 260), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    labels_spec = {
        "line.0.quantity": value,
        "line.0.total": "400",
        "invoice.payable": "400",
    }
    cells = []
    for ordinal, (field_name, text) in enumerate(labels_spec.items()):
        left = 12
        top = 12 + ordinal * 45
        right = 345
        bottom = top + 34
        draw.text((left + 5, top + 8), text, fill="black", font=font)
        cells.append(SimpleNamespace(
            field_name=field_name,
            raw_value=text,
            confidence=88.0,
            status="EXTRACTED",
            reason="Synthetic E-70 provenance test cell.",
            bbox=(left, top, right, bottom),
        ))
    image.save(image_path, format="PNG")
    image.close()
    evidence_dir = write_review_evidence(
        tmp_path / f"evidence-{sample_id}",
        (ReviewPageSource(
            page_index=1,
            image_path=image_path,
            pipeline_status="REVIEW",
            layout_status="OK",
            layout_reason="Synthetic test geometry.",
            pipeline_reason="Synthetic provenance test.",
            cell_results=tuple(cells),
        ),),
    )
    labels_path = build_operator_label_template(evidence_dir)
    labels_doc = json.loads(labels_path.read_text(encoding="utf-8"))
    for entry in labels_doc["entries"]:
        entry["read_correctly"] = True
        entry["corrected_value"] = None
    labels_path.write_text(
        json.dumps(labels_doc, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    return capture_dir, evidence_dir, labels_path, image_path


def test_trained_bank_records_source_page_provenance(tmp_path: Path, monkeypatch):
    import image_extraction_adapter.operator_training as training
    monkeypatch.setattr(training, "_page_layout_observation", _fake_observation)
    sample = _make_sample(tmp_path, "prov")
    capture_dir, _evidence, labels_path, image_path = sample
    report = build_operator_training_report(
        ((capture_dir, sample[1], labels_path),), currency_unit="rial")
    import hashlib
    digest = hashlib.sha256(image_path.read_bytes()).hexdigest()
    provenance = report.glyph_templates.provenance
    assert provenance, "trained bank must carry template provenance"
    assert {"image": str(image_path.resolve()), "sha256": digest} in [
        {"image": str(record.get("image")), "sha256": str(record.get("sha256"))}
        for record in provenance
    ]


def test_trained_bank_passes_provenance_gate_but_refuses_training_image(tmp_path: Path, monkeypatch):
    import image_extraction_adapter.operator_training as training
    monkeypatch.setattr(training, "_page_layout_observation", _fake_observation)
    sample = _make_sample(tmp_path, "gate")
    capture_dir, evidence_dir, labels_path, image_path = sample
    report = build_operator_training_report(
        ((capture_dir, evidence_dir, labels_path),), currency_unit="rial")
    bank_path = tmp_path / "glyph-templates.local.json"
    bank_path.write_bytes(
        json.dumps(report.glyph_templates.to_json_dict(), ensure_ascii=False).encode("utf-8"))

    # (1) A non-training image passes the provenance gate (no provenance error).
    outsider = tmp_path / "outsider.png"
    Image.new("RGB", (50, 50), "white").save(outsider, format="PNG")
    assert_no_template_leakage(outsider, report.glyph_templates.provenance)

    # (2) The training page itself is still refused as an evaluation image.
    try:
        assert_no_template_leakage(image_path, report.glyph_templates.provenance)
    except TemplateLeakageError:
        pass
    else:
        raise AssertionError("training image must be refused by the leakage guard")

    # (3) The full pipeline in evaluation mode refuses the training image and
    #     does not raise the missing-provenance error for a fresh image.
    try:
        extract_pipeline_v0(image_path, templates_path=bank_path, evaluation=True)
    except TemplateLeakageError:
        pass
    else:
        raise AssertionError("evaluation on the training page must fail with TemplateLeakageError")

    result = extract_pipeline_v0(outsider, templates_path=bank_path, evaluation=True)
    assert result is not None  # provenance gate passed; REVIEW routing is fine

    # (4) An empty-provenance bank still fails closed (the pre-fix contract).
    try:
        assert_no_template_leakage(outsider, [])
    except TemplateProvenanceError:
        pass
    else:
        raise AssertionError("empty provenance must stay fail-closed")
