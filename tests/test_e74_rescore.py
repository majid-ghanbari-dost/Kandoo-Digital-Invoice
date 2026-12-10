"""Pins for scripts/run_e74_rescore.py — PY-B T-001 + T-002 (E-74 two-raster
re-score and its synthetic-family vacuity closer).

These tests pin (a) the label sets to their sources of truth, (b) the fixture
hashes, (c) the numeric normalizer, (d) the gate semantics (a vacuous zero is
NOT a pass), (e) the scoring classifications against a FAKE pipeline result,
and (f) the T-002 synthetic-family fixture design plus its non-vacuous
holdout read (train/holdout split, arithmetic consistency, and
EXTRACTED-but-wrong = 0 at real extraction coverage).  The live two-raster
extraction on the frozen real-layout rasters is intentionally NOT run in CI
(it is the recorded evidence artifact, produced on demand by the script).
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import run_e74_rescore as rescore  # noqa: E402
from run_e74_rescore import (  # noqa: E402
    LANE_FAMILY_BLOCKERS,
    LANE_FAMILY_PAGES,
    LANE_FAMILY_RENDER_CONFIGS,
    SYNTHETIC_PATH,
    collect_lane_family_arm,
    render_lane_family_page,
)


def test_invoice34_labels_match_the_r009_truth_table_in_py_t2():
    text = (ROOT / "TASKS" / "PY-T2.md").read_bytes().decode("utf-8")
    # The corrected R-009 table (TASKS/PY-T2.md) carries these exact values.
    assert "12,926,922" in text and "12,159,159" in text
    assert "12,525,252" in text and "12,440,096" in text
    assert "49,547,790" in text and "49,547,706" in text  # controlling + obsolete
    assert rescore.INVOICE34_LABELS["invoice.payable"] == "49547790"
    assert rescore.INVOICE34_LABELS["line.0.quantity"] == "2"
    assert rescore.INVOICE34_LABELS["line.1.quantity"] == "6"
    assert rescore.INVOICE34_LABELS["line.2.quantity"] == "2"
    assert rescore.INVOICE34_LABELS["line.3.quantity"] == "9"
    assert len(rescore.INVOICE34_LABELS) == 9


def test_disputed_fields_are_exactly_the_reference_read_conflicts():
    assert set(rescore.INVOICE34_DISPUTED) == {
        "line.0.total", "line.1.total", "line.3.quantity", "line.3.total",
    }
    # The five scoreable fields stay the independently confirmed ones.
    assert set(rescore.INVOICE34_LABELS) - set(rescore.INVOICE34_DISPUTED) == {
        "line.0.quantity", "line.1.quantity", "line.2.quantity",
        "line.2.total", "invoice.payable",
    }


def test_fixture_hashes_are_pinned():
    rescore.verify_fixture_hashes()  # raises on any raster/label drift


def test_synthetic_labels_parse_from_self_labels():
    labels = rescore.load_synthetic_labels()
    assert labels == {
        "line.0.quantity": "2", "line.0.total": "3180000",
        "line.1.quantity": "3", "line.1.total": "987000",
        "line.2.quantity": "1", "line.2.total": "1425000",
        "line.3.quantity": "4", "line.3.total": "4720000",
        "invoice.payable": "10312000",
    }


def test_normalize_numeric_handles_persian_digits_and_separators():
    assert rescore.normalize_numeric("۱۲,۶۲۶,۲۶۲") == "12626262"
    assert rescore.normalize_numeric("۴۹,۵۴۷,۷۰۶") == "49547706"
    assert rescore.normalize_numeric("٤٥") == "45"  # Arabic-Indic digits
    assert rescore.normalize_numeric("2") == "2"
    assert rescore.normalize_numeric("") == ""


def test_gate_semantics_vacuous_zero_is_not_a_pass():
    assert rescore._gate_verdict(0, 0)["result"] == "NOT MET (vacuous at zero coverage)"
    assert rescore._gate_verdict(0, 3)["result"] == "PASS"
    fail = rescore._gate_verdict(2, 5)
    assert fail["result"] == "FAIL"
    assert fail["extracted_but_wrong"] == 2


def _fake_result(cells, attention=(), status="REVIEW", reason="onboarding required"):
    return SimpleNamespace(
        status=status,
        reason=reason,
        layout_status="OK",
        row_count=4,
        cell_results=tuple(cells),
        attention_cells=tuple(attention),
        arithmetic_gate=None,
        glyph_drift={"status": "REVIEW", "reason": reason, "triggered_symbols": ["1"],
                     "mean_distance_by_symbol": {"1": 0.33}},
    )


def _cell(field, raw, status):
    return SimpleNamespace(field_name=field, raw_value=raw, status=status, reason=None)


def test_score_raster_classifications_and_reconciliation(monkeypatch):
    labels = {
        "line.0.quantity": "2", "line.0.total": "100",
        "invoice.payable": "200",
    }
    cells = [
        _cell("line.0.quantity", "۲", "EXTRACTED"),      # correct
        _cell("line.0.total", "۹۹", "EXTRACTED"),         # extracted-but-wrong
        _cell("invoice.payable", "۲۰۰", "REVIEW"),       # review (not extracted)
    ]
    monkeypatch.setattr(
        rescore, "extract_pipeline_v0",
        lambda *args, **kwargs: _fake_result(cells),
    )
    row = rescore.score_raster(
        rescore.INVOICE34_PATH, labels, scoreable=set(labels), not_scored={},
    )
    counts = row["counts"]
    assert counts == {
        "extracted": 2, "correct": 1, "extracted_but_wrong": 1, "review": 1, "missing": 0,
    }
    assert row["gate"]["result"] == "FAIL"
    by_field = {f["field"]: f for f in row["fields"]}
    assert by_field["line.0.quantity"]["classification"] == "EXTRACTED"
    assert by_field["line.0.total"]["classification"] == "EXTRACTED-but-wrong"
    assert by_field["invoice.payable"]["classification"] == "REVIEW"


def test_score_raster_vacuous_at_zero_extraction(monkeypatch):
    labels = {"invoice.payable": "200"}
    cells = [_cell("invoice.payable", "۲۰۰", "REVIEW")]
    monkeypatch.setattr(
        rescore, "extract_pipeline_v0",
        lambda *args, **kwargs: _fake_result(cells),
    )
    row = rescore.score_raster(
        rescore.INVOICE34_PATH, labels, scoreable=set(labels), not_scored={},
    )
    assert row["counts"]["extracted"] == 0
    assert row["gate"]["result"] == "NOT MET (vacuous at zero coverage)"
    # raw-candidate diagnostic still reports the read match honestly
    assert row["raw_candidate_matches_on_scoreable"] == 1


def test_score_raster_counts_exclude_not_scored_fields(monkeypatch):
    labels = {"line.0.quantity": "2", "line.0.total": "100"}
    cells = [
        _cell("line.0.quantity", "۲", "REVIEW"),
        _cell("line.0.total", "۵", "EXTRACTED"),  # wrong, but NOT scoreable
    ]
    monkeypatch.setattr(
        rescore, "extract_pipeline_v0",
        lambda *args, **kwargs: _fake_result(cells),
    )
    row = rescore.score_raster(
        rescore.INVOICE34_PATH,
        labels,
        scoreable={"line.0.quantity"},
        not_scored={"line.0.total": "label conflict"},
    )
    # The wrong-but-unscored field must not fail the gate.
    assert row["counts"] == {
        "extracted": 0, "correct": 0, "extracted_but_wrong": 0, "review": 1, "missing": 0,
    }
    assert row["gate"]["result"] == "NOT MET (vacuous at zero coverage)"
    assert row["not_scored_fields"] == {"line.0.total": "label conflict"}


def test_schema_and_honesty_label():
    assert rescore.SCHEMA_VERSION == "e74.two-raster-rescore.v3"
    doc = rescore.__doc__
    assert "SYNTHETIC" in doc or "synthetic" in doc
    assert "EXTRACTED-but-wrong" in doc
    assert "collect_lane_family_arm" in rescore.collect_rescore.__code__.co_names
    assert "lane-synthetic-01" in doc


# ---------------------------------------------------------------------------
# T-002: synthetic-family fixture design + non-vacuous holdout coverage.
# ---------------------------------------------------------------------------

def _fa_int(text: str) -> int:
    return int(rescore.normalize_numeric(text))


def test_family_pages_are_arithmetically_consistent_with_distinct_comma_blocks():
    """Fixture design pins: sums exact, and every amount's comma blocks differ.

    detect_payable_bbox returns None when two candidate clusters have
    near-equal widths, which any amount with repeated identical comma blocks
    (e.g. 12,000,000) provokes.  The family values must keep distinct blocks.
    """
    for spec in rescore.SYNTHETIC_FAMILY_PAGES:
        values = spec["values"]
        assert len(values["quantities"]) == 4
        assert len(values["line_totals"]) == 4
        assert sum(_fa_int(t) for t in values["line_totals"]) == _fa_int(values["payable"])
        for amount in [*values["line_totals"], values["payable"]]:
            blocks = amount.split(",")[1:]
            assert len(blocks) == len(set(blocks)), (spec["page_id"], amount)


def test_family_roles_cover_all_glyphs_and_keep_holdout_untrained():
    roles = [spec["role"] for spec in rescore.SYNTHETIC_FAMILY_PAGES]
    assert roles.count("train") == 3 and roles.count("holdout") == 1
    train_specs = [s for s in rescore.SYNTHETIC_FAMILY_PAGES if s["role"] == "train"]
    holdout_spec = next(s for s in rescore.SYNTHETIC_FAMILY_PAGES if s["role"] == "holdout")
    assert holdout_spec["page_id"] not in {s["page_id"] for s in train_specs}

    def glyphs(spec):
        text = "".join(
            [*spec["values"]["quantities"], *spec["values"]["line_totals"], spec["values"]["payable"]]
        )
        return {ch for ch in text}

    train_glyphs = set().union(*(glyphs(s) for s in train_specs))
    assert glyphs(holdout_spec) <= train_glyphs


def test_synthetic_family_arm_reads_the_holdout_non_vacuously(tmp_path):
    """The vacuity closer: a never-trained-on holdout page must reach real
    EXTRACTED coverage with EXTRACTED-but-wrong = 0 under the leakage guard."""
    record = rescore.collect_synthetic_family_arm(tmp_path)
    if record["status"] == "BLOCKED_FONT_UNAVAILABLE":
        pytest.skip(record["detail"])
    assert record["status"] == "OK", record.get("detail")
    assert record["render"]["numeric_px"] == 21
    assert record["render"]["payable_px"] == 21
    train_ids = {page["page_id"] for page in record["train_pages"]}
    assert len(train_ids) == 3
    assert all(not page_id.startswith("e74-holdout") for page_id in train_ids)

    (row,) = record["rasters"]
    counts = row["counts"]
    assert counts["extracted"] == 9
    assert counts["correct"] == 9
    assert counts["extracted_but_wrong"] == 0
    assert counts["review"] == 0 and counts["missing"] == 0
    assert row["raw_candidate_matches_on_scoreable"] == 9
    assert row["gate"]["result"] == "PASS"
    assert row["pipeline_status"] == "AUTO_CANDIDATE"
    assert row["synthetic"] is True


def test_labels_scored_by_the_arm_are_normalized_ascii():
    """The arm must score normalize_numeric(labels) against normalize_numeric(raw)
    — a Persian-digit label string would mislabel correct reads as wrong."""
    record = rescore.collect_synthetic_family_arm(Path(tempfile.mkdtemp()))
    if record["status"] != "OK":
        return
    for field, text in record["expected_text"].items():
        assert record["expected_text"][field] == text
    row = record["rasters"][0]
    by_field = {f["field"]: f for f in row["fields"]}
    for field, text in record["expected_text"].items():
        assert by_field[field]["label"] == rescore.normalize_numeric(text)
        assert by_field[field]["raw_candidate_matches_label"] is True


# ---------------------------------------------------------------------------
# T-004: lane-family companion design, the measured 2/3 blocker, and the arm's
# honest behaviour.  (The full arm run is the recorded evidence artifact; CI
# pins the design, the blocker, and a smoke run of the machinery.)
# ---------------------------------------------------------------------------

def _lane_pages_problems(spec):
    quantities = spec["values"]["quantities"]
    totals = spec["values"]["line_totals"]
    problems = list(zip(quantities, totals))
    expected = sum(_fa_int(value) for value in totals)
    assert expected < 1_000_000_000
    assert _fa_int(spec["values"]["payable"]) == expected
    return problems, totals


def test_lane_family_pages_meet_design_lock():
    for spec in LANE_FAMILY_PAGES:
        problems, totals = _lane_pages_problems(spec)
        assert len(problems) == 4
        for quantity, total in problems:
            assert _fa_int(total) % _fa_int(quantity) == 0
        for value in totals + [spec["values"]["payable"]]:
            assert len(re.findall(",", value)) == 2
    all_totals = [total for spec in LANE_FAMILY_PAGES for total in spec["values"]["line_totals"]]
    assert len(set(all_totals)) == 12


def test_lane_raster_23_pair_is_below_frozen_margin():
    """T-004 blocker pin: the SCORING raster's own ۲/۳ glyphs measure below the
    frozen min_margin 0.150 (grid distance + 2x geometry, per-glyph reference),
    so no in-family bank can accept them honestly."""
    from PIL import Image

    from image_extraction_adapter import glyph_classifier as gc
    from image_extraction_adapter.preprocessing import crop_spatial_cells, detect_layout_safe

    with Image.open(SYNTHETIC_PATH) as opened:
        img = opened.convert("RGB")
    safety = detect_layout_safe(img)
    spatial = SimpleNamespace(
        column_boundaries=tuple(safety.geometry.column_boundaries),
        row_bands=tuple(tuple(band) for band in safety.geometry.row_bands),
        assessments=(),
    )
    glyphs = {}
    for crop in crop_spatial_cells(img, spatial, include_descriptions=False, include_payable=False):
        if crop.field_name in {"line.0.quantity", "line.1.quantity"}:
            binary, _ = gc._binarize(crop.image)
            _, _, components = gc.segment_cell(binary)
            assert len(components) == 1
            glyphs[crop.field_name] = components[0]
    assert set(glyphs) == {"line.0.quantity", "line.1.quantity"}
    grids = {
        name: (gc._grid(glyph), gc._geometry(glyph, glyph.top, glyph.height))
        for name, glyph in glyphs.items()
    }
    left, right = grids["line.0.quantity"], grids["line.1.quantity"]
    pair_distance = (
        sum(abs(a - b) for a, b in zip(left[0], right[0])) / len(left[0])
        + 2.0 * sum(abs(a - b) for a, b in zip(left[1], right[1])) / 4
    )
    assert 0 < pair_distance < 0.150


def test_lane_family_drift_baseline_is_valid_leave_one_out(tmp_path):
    from image_extraction_adapter import drift_monitor as dm

    from run_e74_rescore import build_lane_family_drift_baseline, LANE_FAMILY_FONT
    from synthetic_thermal_invoice import build_synthetic_glyph_bank

    pages = [
        render_lane_family_page(spec, LANE_FAMILY_FONT, 17, tmp_path / f"{spec['page_id']}.png",
                                supersample=2, phase=0.0)
        for spec in LANE_FAMILY_PAGES
    ]
    bank = tmp_path / "b.json"
    build_synthetic_glyph_bank(pages, bank)
    out = tmp_path / "b.drift.json"
    baseline = build_lane_family_drift_baseline(pages, bank, out)
    assert baseline["calibration"]["method"] == "leave_one_out_cross_config"
    assert len(baseline["symbols"]) == 11
    assert set(baseline["symbols"]) == set(dm.load_glyph_drift_baseline(out)["symbols"])
    for entry in baseline["symbols"].values():
        assert entry["bound"] >= 0
        assert entry["sample_count"] == len(pages)


def test_lane_family_arm_smoke_is_honest(monkeypatch, tmp_path):
    """The arm must always report honest counts and the measured blockers;
    it never claims extraction coverage that did not happen."""
    import run_e74_rescore as mod

    monkeypatch.setattr(mod, "LANE_FAMILY_PAGES", LANE_FAMILY_PAGES[:1])
    monkeypatch.setattr(mod, "LANE_FAMILY_RENDER_CONFIGS", LANE_FAMILY_RENDER_CONFIGS[:1])
    arm = collect_lane_family_arm(tmp_path)
    assert arm["status"] == "OK"
    assert arm["blockers"] == list(LANE_FAMILY_BLOCKERS)
    assert arm["drift_calibration"] == "leave_one_out_cross_config (train pages only)"
    assert len(arm["train_pages"]) == 1
    row = arm["rasters"][0]
    assert row["counts"]["extracted_but_wrong"] == 0
    assert row["counts"]["extracted"] + row["counts"]["review"] + row["counts"]["missing"] == 9
    assert row["raw_candidate_matches_on_scoreable"] >= 1  # real raw diagnostics, non-vacuous
    for field in row["fields"]:
        if field["classification"] == "REVIEW":
            assert field["reason"]
    if row["counts"]["extracted"] == 0:
            assert "nothing was extracted" in row["gate"]["note"]
