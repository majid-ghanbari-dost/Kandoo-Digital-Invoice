"""Doc/CI boundary checks for the Persian RUN-LOCAL.md guide.

ANY-AGENT documentation hardening (PM-36): pin shared commands and make local
dependency pins and runner-specific differences explicit.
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
        "scripts/run_order16_harness.py",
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


def test_run_local_documents_runner_specific_dependency_and_e72_scope():
    doc = _read("RUN-LOCAL.md")
    assert "نه رونویسی دقیق فرمان‌های runner" in doc
    assert "python -m pip install pytest Pillow 'jsonschema>=4.18,<5'" in doc
    assert "o15-extractor.yml" in doc
    assert "scripts/run_order16_harness.py" in doc
    assert "پذیرش دادهٔ واقعی/اپراتوری E-70 یا E-74 نیست" in doc
    assert "pyinstaller==6.22.3" in doc
    assert "نه تأیید runtime یا countersignature از C# و PHP" in doc
