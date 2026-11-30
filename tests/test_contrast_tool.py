"""Pins for scripts/verify_contrast_pair.py (ANY AGENT test hardening, PY-B).

The expected ratios are the independent hand computations recorded in the
Q-REVIEW-* passes of 2026-11-29/30; each was cross-checked against the other
lanes' own claimed figures (PRs #86, #92, #94) and against PY-A's opacity
compositing finding (Q-REVIEW-PR94.md). Tolerances are +/- 0.02 to absorb
rounding at the second decimal, nothing more.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from verify_contrast_pair import composite, contrast, luminance, parse_hex  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_contrast_pair.py"


# (fg, bg, expected ratio, expected pass at 4.5)
KNOWN_PAIRS = [
    ("2B1D0E", "FFF8E7", 15.43, True),   # ink on cream — the UI-QUALITY-SPEC title-bar pair (PR #86: 15.44)
    ("2B1D0E", "FFFFFF", 16.34, True),   # ink on white (PR #92's best pair, exact)
    ("8C7B5E", "F5E9C8", 3.40, False),   # board nav gray on wax — the failing pair PR #94 darkened
    ("756348", "F5E9C8", 4.78, True),    # PR #94's replacement on wax
    ("756348", "FFFFFF", 5.78, True),    # PR #94's replacement on white
    ("5A4630", "F5E9C8", 7.38, True),    # PR #92's worst pair (claim 7.38)
    ("000000", "FFFFFF", 21.0, True),    # formula anchor
]


@pytest.mark.parametrize("fg,bg,expected,should_pass", KNOWN_PAIRS)
def test_known_pairs_match_independent_hand_computations(fg, bg, expected, should_pass):
    ratio = contrast(parse_hex(fg), parse_hex(bg))
    assert abs(ratio - expected) <= 0.02, f"{fg}/{bg}: {ratio:.4f} vs {expected}"
    assert (ratio >= 4.5) is should_pass


def test_opacity_compositing_reproduces_pya_finding():
    """Q-REVIEW-PR94.md: #756348 at 0.6 on white renders ~#ACA191 = ~2.54:1 — source-hex passes, rendered fails."""
    white = parse_hex("FFFFFF")
    rendered = composite(parse_hex("756348"), white, 0.6)
    assert rendered == (0xAC, 0xA1, 0x91)
    ratio = contrast(rendered, white)
    assert abs(ratio - 2.54) <= 0.02
    assert ratio < 4.5  # the trap: the opaque source hex is 5.78:1 and passes
    assert contrast(parse_hex("756348"), white) > 4.5


def test_composite_endpoints():
    bg = parse_hex("123456")
    fg = parse_hex("ABCDEF")
    assert composite(fg, bg, 0.0) == bg
    assert composite(fg, bg, 1.0) == fg


def test_luminance_anchors():
    assert luminance((0, 0, 0)) == 0.0
    assert abs(luminance((255, 255, 255)) - 1.0) < 1e-9


def test_parse_hex_variants_and_errors():
    assert parse_hex("#abc") == (0xAA, 0xBB, 0xCC)
    assert parse_hex("FFF8E7") == (0xFF, 0xF8, 0xE7)
    with pytest.raises(Exception):
        parse_hex("nothex")
    with pytest.raises(Exception):
        parse_hex("12345")


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def test_cli_pass_fail_exit_codes():
    ok = _run("5A4630", "F5E9C8")
    assert ok.returncode == 0
    assert "PASS" in ok.stdout and "7.38" in ok.stdout

    bad = _run("8C7B5E", "F5E9C8")
    assert bad.returncode == 1
    assert "FAIL" in bad.stdout and "3.40" in bad.stdout


def test_cli_compositing_flag_shows_rendered_color():
    out = _run("756348", "FFFFFF", "--fg-opacity", "0.6")
    assert out.returncode == 1
    assert "rendered=#ACA191" in out.stdout
    assert "2.54" in out.stdout


def test_cli_usage_error_exit_code():
    bad = _run("756348", "FFFFFF", "--fg-opacity", "2")
    assert bad.returncode == 2
