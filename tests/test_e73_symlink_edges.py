"""Symlink edge regressions for capture-folder intake (PY-B ANY-AGENT hardening).

Pair review of PR #24 (tests/test_e73_capture_robustness.py) verified its three
canonical-artifact symlink claims and probed two edges the file did not pin.
This module freezes the observed, fail-safe behavior of those edges:

1. a symlinked EXTRA file is listed by name only — its target is never read,
   never serialized, and its target name never leaks into results/evidence;
2. a mixed folder (real page1 + symlinked page2) is blocked BEFORE extraction
   runs at all, with ``INVALID_PNG``, and the outside image is never embedded.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import image_extraction_adapter.capture_folder as capture_folder_adapter
from image_extraction_adapter.capture_folder import (
    extract_capture_folder,
    inspect_capture_batch,
)


def _job(folder: Path, page_count: int = 2) -> Path:
    folder.mkdir(parents=True)
    (folder / "capture.spl").write_bytes(b"SYNTHETIC SPL envelope\n")
    (folder / "Report.txt").write_text(
        f"Spool job ID: synthetic-edges-{folder.name}\nPage count: {page_count}\n",
        encoding="utf-8", newline="\n")
    for index in range(1, page_count + 1):
        Image.new("RGB", (32, 24), "white").save(folder / f"page{index}.png", format="PNG")
    return folder


def test_symlinked_extra_file_is_name_only_and_never_followed(tmp_path):
    folder = _job(tmp_path / "extra-symlink", page_count=1)
    outside = tmp_path / "outside-secret.txt"
    outside.write_text("EXTRA-OUTSIDE-SENTINEL", encoding="utf-8")
    (folder / "notes.txt").symlink_to(outside)

    output = tmp_path / "ev-extra"
    result = extract_capture_folder(folder, review_evidence_dir=output)

    # The extra is listed by its own name; the symlink target is an unparsed,
    # unreferenced black box (content and target name stay outside everything).
    assert result["artifacts"]["extra_files"] == ["notes.txt"]
    assert outside.name not in json.dumps(result, ensure_ascii=False)
    for evidence_file in ("review-evidence-v1.json", "review-queue.html"):
        text = (output / evidence_file).read_text(encoding="utf-8")
        assert "EXTRA-OUTSIDE-SENTINEL" not in text
        assert outside.name not in text


def test_symlinked_batch_job_directory_is_held_without_following_target(tmp_path, monkeypatch):
    batch = tmp_path / "capture-queue"
    batch.mkdir()
    target = _job(tmp_path / "outside-job", page_count=1)
    symlink = batch / "Job_external"
    try:
        symlink.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"directory symlinks are unavailable in this environment: {exc}")

    inspected: list[Path] = []

    def must_not_inspect(path):
        inspected.append(Path(path))
        raise AssertionError("a symlinked batch entry must not be followed into its target")

    monkeypatch.setattr(capture_folder_adapter, "inspect_capture_folder", must_not_inspect)
    items = inspect_capture_batch(batch)

    assert len(items) == 1
    assert items[0].ordinal == 1
    assert items[0].status == "REVIEW"
    assert items[0].capture is None
    assert {problem.code for problem in items[0].problems} == {"UNSAFE_BATCH_SYMLINK"}
    assert inspected == []
    assert str(target) not in repr(items)
    assert "synthetic-edges-outside-job" not in repr(items)


def test_symlinked_non_artifact_batch_entry_is_held_without_following_target(tmp_path, monkeypatch):
    batch = tmp_path / "capture-queue"
    batch.mkdir()
    target = tmp_path / "outside-job.bin"
    target.write_bytes(b"SYNTHETIC EXTERNAL NON-ARTIFACT SENTINEL")
    symlink = batch / "Job_external"
    try:
        symlink.symlink_to(target)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"file symlinks are unavailable in this environment: {exc}")

    inspected: list[Path] = []

    def must_not_inspect(path):
        inspected.append(Path(path))
        raise AssertionError("a symlinked non-artifact batch entry must not be followed")

    monkeypatch.setattr(capture_folder_adapter, "inspect_capture_folder", must_not_inspect)
    items = inspect_capture_batch(batch)

    assert len(items) == 1
    assert items[0].ordinal == 1
    assert items[0].status == "REVIEW"
    assert items[0].capture is None
    assert {problem.code for problem in items[0].problems} == {"UNSAFE_BATCH_SYMLINK"}
    assert inspected == []
    assert str(target) not in repr(items)
    assert "SYNTHETIC EXTERNAL NON-ARTIFACT SENTINEL" not in repr(items)


def test_batch_summary_cli_reports_symlink_entry_without_leaking_target(tmp_path):
    batch = tmp_path / "capture-queue"
    batch.mkdir()
    target = _job(tmp_path / "outside-job", page_count=1)
    symlink = batch / "Job_external"
    try:
        symlink.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"directory symlinks are unavailable in this environment: {exc}")

    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "inspect_capture_batch.py"),
            "--capture-root",
            str(batch),
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert result.returncode == 10
    payload = json.loads(result.stdout.decode("utf-8"))
    assert payload["job_count"] == 1
    assert payload["ready_count"] == 0
    assert payload["review_count"] == 1
    assert payload["items"] == [{
        "ordinal": 1,
        "status": "REVIEW",
        "problem_codes": ["UNSAFE_BATCH_SYMLINK"],
    }]
    combined_output = result.stdout.decode("utf-8") + result.stderr.decode("utf-8")
    assert str(batch) not in combined_output
    assert str(target) not in combined_output
    assert "synthetic-edges-outside-job" not in combined_output


def test_mixed_real_and_symlinked_pages_block_before_extraction(tmp_path, monkeypatch):
    folder = _job(tmp_path / "mixed-pages", page_count=2)
    outside_png = tmp_path / "outside-page.png"
    Image.new("RGB", (32, 24), "black").save(outside_png, format="PNG")
    (folder / "page2.png").unlink()
    (folder / "page2.png").symlink_to(outside_png)

    extraction_calls: list[bool] = []

    def must_not_extract(*_args, **_kwargs):
        extraction_calls.append(True)
        raise AssertionError("a symlinked page must block the whole folder before extraction")

    monkeypatch.setattr(capture_folder_adapter, "extract_pipeline_v0", must_not_extract)
    output = tmp_path / "ev-mixed"
    result = extract_capture_folder(folder, review_evidence_dir=output)

    assert result["status"] == "BLOCKED"
    assert "INVALID_PNG" in {error["code"] for error in result["errors"]}
    assert extraction_calls == []
    document = json.loads((output / "review-evidence-v1.json").read_text(encoding="utf-8"))
    # Page 1 keeps its picture-only review item; the symlinked page 2 yields none.
    assert [item["page_index"] for item in document["items"]] == [1]
    assert all(item["status"] == "BLOCKED" for item in document["items"])
    queue = (output / "review-queue.html").read_text(encoding="utf-8")
    assert outside_png.name not in queue
