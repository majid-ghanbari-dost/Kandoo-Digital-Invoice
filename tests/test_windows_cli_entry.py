"""Smoke test for the PyInstaller entry point (PY-B test hardening, PM-36).

``scripts/windows_cli_entry.py`` is the frozen bundle's ``__main__``; this
smoke runs it as a real subprocess so the import chain behind the one-folder
executable is exercised on every OS, not only on the Windows CI runner.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def _run_entry(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "windows_cli_entry.py"), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=120,
        check=False,
    )


def test_entry_extract_help_matches_frozen_bundle_contract():
    result = _run_entry("extract", "--help")
    assert result.returncode == 0, result.stderr[-800:]
    assert "--image" in result.stdout
    assert "--capture-folder" in result.stdout


def test_entry_onboard_help_lists_commands():
    result = _run_entry("onboard", "--help")
    assert result.returncode == 0, result.stderr[-800:]
    for command in ("build", "verdict", "register-type"):
        assert command in result.stdout
