"""Unit tests for the Windows bundle data-copy step (PY-B test hardening, PM-36).

``copy_windows_bundle_data.py`` normally runs only on the Windows CI runner;
these tests exercise its file contract on any OS so path/input bugs surface in
the regular suite instead of the one-folder job.
"""
from __future__ import annotations

from pathlib import Path
import importlib
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import copy_windows_bundle_data as cwbd  # noqa: E402

REQUIRED_INPUTS = (
    "src/templates_bank_default.json",
    "src/glyph_drift_baseline_v1.json",
    "schemas/canonical_invoice_v0.json",
    "tests/fixtures/real/labels.json",
    "tests/fixtures/real/29.png",
    "tests/fixtures/real/31.png",
    "tests/fixtures/real/32.png",
    "tests/fixtures/real/33.png",
)


def _fake_repo(root: Path, *, drop: str | None = None) -> Path:
    bundle = root / "dist" / "kandoo-extract"
    bundle.mkdir(parents=True)
    (bundle / "kandoo-extract.exe").write_bytes(b"fake-exe")
    for relative in REQUIRED_INPUTS:
        if relative == drop:
            continue
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"payload:{relative}".encode("utf-8"))
    mode_b = root / "schemas" / "mode-b" / "v1"
    if "schemas/mode-b/v1" != drop:
        mode_b.mkdir(parents=True, exist_ok=True)
        (mode_b / "mode-b-v1.schema.json").write_bytes(b"{}")
    return bundle


def test_copy_step_copies_every_required_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bundle = _fake_repo(tmp_path)
    monkeypatch.setattr(cwbd, "ROOT", tmp_path)
    monkeypatch.setattr(cwbd, "BUNDLE", bundle)
    assert cwbd.main() == 0
    for relative in REQUIRED_INPUTS:
        copied = bundle / relative
        assert copied.is_file(), f"missing in bundle: {relative}"
        assert copied.read_bytes() == f"payload:{relative}".encode("utf-8")
    assert (bundle / "schemas" / "mode-b" / "v1" / "mode-b-v1.schema.json").is_file()


def test_copy_step_requires_the_frozen_executable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bundle = _fake_repo(tmp_path)
    (bundle / "kandoo-extract.exe").unlink()
    monkeypatch.setattr(cwbd, "ROOT", tmp_path)
    monkeypatch.setattr(cwbd, "BUNDLE", bundle)
    with pytest.raises(FileNotFoundError, match="kandoo-extract.exe"):
        cwbd.main()


def test_copy_step_names_a_missing_required_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bundle = _fake_repo(tmp_path, drop="tests/fixtures/real/31.png")
    monkeypatch.setattr(cwbd, "ROOT", tmp_path)
    monkeypatch.setattr(cwbd, "BUNDLE", bundle)
    with pytest.raises(FileNotFoundError, match="31.png"):
        cwbd.main()


def test_copy_step_requires_mode_b_schema_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bundle = _fake_repo(tmp_path, drop="schemas/mode-b/v1")
    monkeypatch.setattr(cwbd, "ROOT", tmp_path)
    monkeypatch.setattr(cwbd, "BUNDLE", bundle)
    with pytest.raises(FileNotFoundError, match="Mode B"):
        cwbd.main()


def test_real_repo_inputs_all_exist():
    """The real checkout must satisfy the same contract the copy step enforces."""
    for relative in REQUIRED_INPUTS:
        assert (ROOT / relative).is_file(), f"repo lost bundle input: {relative}"
    assert (ROOT / "schemas" / "mode-b" / "v1").is_dir()
    importlib.reload(cwbd)  # leave module state pointing at the real ROOT
