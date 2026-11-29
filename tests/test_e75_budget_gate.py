"""E-75 bundle/startup budget gate (PY-B, PM-36) — regression guard tests.

The 2026-11-29 trim (35.787 → 22.286 MiB, −37.7%) must not silently regress:
`verify_windows_bundle.py` fails closed when the one-folder bundle or the
startup median exceeds its budget. Raising a budget is a reviewed change.
"""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from verify_windows_bundle import (  # noqa: E402
    BUNDLE_BUDGET_BYTES,
    STARTUP_MEDIAN_BUDGET_S,
    _budget_violations,
)


def test_budgets_leave_headroom_over_the_landed_trim():
    # The verified landing point (run 46167615116): 23,368,693 bytes / 22.286
    # MiB and 0.1446 s median. Budgets must stay above it with room to breathe.
    assert BUNDLE_BUDGET_BYTES >= 23_368_693 * 1.10
    assert STARTUP_MEDIAN_BUDGET_S >= 0.1446 * 2


def test_within_budget_is_silent():
    assert _budget_violations(23_368_693, 0.1446) == []
    assert _budget_violations(BUNDLE_BUDGET_BYTES, STARTUP_MEDIAN_BUDGET_S) == []


def test_bundle_over_budget_fails_with_actionable_message():
    violations = _budget_violations(BUNDLE_BUDGET_BYTES + 1, 0.1)
    assert len(violations) == 1
    assert "exceeds the E-75 budget" in violations[0]
    assert "reviewed change" in violations[0]


def test_startup_over_budget_fails_with_actionable_message():
    violations = _budget_violations(1000, STARTUP_MEDIAN_BUDGET_S + 0.01)
    assert len(violations) == 1
    assert "startup median" in violations[0]


def test_both_over_budget_report_both():
    violations = _budget_violations(BUNDLE_BUDGET_BYTES + 1, STARTUP_MEDIAN_BUDGET_S + 1)
    assert len(violations) == 2
