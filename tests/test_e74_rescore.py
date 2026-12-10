"""Pins for scripts/run_e74_rescore.py — PY-B T-001 (E-74 two-raster re-score).

These tests pin (a) the label sets to their sources of truth, (b) the fixture
hashes, (c) the numeric normalizer, (d) the gate semantics (a vacuous zero is
NOT a pass), and (e) the scoring classifications against a FAKE pipeline
result. The live two-raster extraction is intentionally NOT run in CI (it is
the recorded evidence artifact, produced on demand by the script).
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import run_e74_rescore as rescore  # noqa: E402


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
    assert rescore.SCHEMA_VERSION == "e74.two-raster-rescore.v1"
    doc = rescore.__doc__
    assert "SYNTHETIC" in doc or "synthetic" in doc
    assert "EXTRACTED-but-wrong" in doc
