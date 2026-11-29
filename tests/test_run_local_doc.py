"""Doc↔CI consistency: RUN-LOCAL.md must mirror the commands CI actually runs.

ANY-AGENT test hardening (PY-B, PM-36): the Persian local-run guide is only
trustworthy if the canonical commands in it stay byte-consistent with
.github/workflows/. This test is the drift alarm.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_run_local_exists_and_pins_canonical_commands():
    doc = _read("RUN-LOCAL.md")
    required = [
        "python3 -m venv .venv",
        "python -m pip install -r requirements-extractor-dev.txt",
        "PYTHONPATH=src python -m pytest -q",
        "scripts/run_e20_second_store.py",
        "scripts/run_e42_synthetic_accuracy_harness.py",
        "scripts/run_e71_per_layout_report.py",
        "scripts/verify_e72_cross_lane.py",
        "scripts/copy_windows_bundle_data.py",
        "scripts/verify_windows_bundle.py",
    ]
    for command in required:
        assert command in doc, f"RUN-LOCAL.md lost canonical command: {command}"


def test_run_local_pytest_command_matches_ci():
    doc = _read("RUN-LOCAL.md")
    tests_workflow = _read(".github/workflows/python-tests.yml")
    # The doc's test command is exactly what the Ubuntu matrix job runs.
    assert "python -m pytest -q" in doc
    assert "run: python -m pytest -q" in tests_workflow
    assert "PYTHONPATH: src" in tests_workflow
    assert "pip install pytest Pillow 'jsonschema>=4.18,<5'" in tests_workflow


def test_run_local_pyinstaller_excludes_match_windows_workflow():
    doc = _read("RUN-LOCAL.md")
    workflow = _read(".github/workflows/windows-build.yml")
    excludes = [
        "PIL.AvifImagePlugin",
        "PIL._avif",
        "PIL.ImageQt",
        "PIL.ImageWin",
        "_hashlib",
        "_ssl",
        "ssl",
    ]
    for module in excludes:
        flag = f"--exclude-module {module}"
        assert flag in doc, f"RUN-LOCAL.md lost exclude flag: {flag}"
        assert flag in workflow, f"windows-build.yml lost exclude flag: {flag}"
