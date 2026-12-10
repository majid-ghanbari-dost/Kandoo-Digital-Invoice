# PR #43 evidence — first non-skip head

- Task: PY-A T-001, E-72 parity-vector publication integrity.
- Base: `main` at `9eb536c422dc18743de7b95d2b263701315a9bf6`.
- First pushed code/test head: `3e8dc89ac7def0bf9b0082dd453188ca2d6465a9`.
- This is the single `docs/evidence/<sha>` directory for PR #43. It records that first non-`[skip ci]` head; later evidence-only documentation commits do not create another directory.

## Local verification on the first head

- `.venv/bin/pytest -q tests/test_e72_cross_lane_acceptance.py tests/test_e72_canonical_v1_2_draft.py` — **12 passed**.
- `PYTHONPATH=src:scripts .venv/bin/python scripts/verify_e72_cross_lane.py` — **PASS**: 57/57 pinned U7-v1 vectors; 7/7 frozen-error negative probes.
- `PYTHONPATH=src:scripts .venv/bin/python scripts/verify_e72_vectors.py` — **PASS**: 2 synthetic E-72 vectors.
- `git diff --check` and `compileall` — **PASS**.

## Required GitHub PR workflows on the first head

All three workflows completed successfully for `3e8dc89ac7def0bf9b0082dd453188ca2d6465a9`:

- [Python tests — run 48505098611](https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/48505098611)
- [O15 extractor bundle — run 48505098144](https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/48505098144)
- [Windows one-folder build — run 48505098407](https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/runs/48505098407)

Optional N-01 and N-04 jobs were skipped. At evidence capture time, CI artifact metadata was unexpired; payloads were not downloaded:

- [extraction-bridge-evidence-48505098611](https://api.github.com/repos/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/artifacts/16382541915/zip)
- [e20-synthetic-48505098611](https://api.github.com/repos/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/artifacts/16383030317/zip)
- [e21-synthetic-48505098611](https://api.github.com/repos/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/artifacts/16382132333/zip)
- [e42-synthetic-accuracy-ubuntu-48505098611](https://api.github.com/repos/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/artifacts/16381334898/zip)
- [order16-python-harness-b7608beacabedf108a55f21f44c10c4a4a2b413d](https://api.github.com/repos/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/artifacts/16383026182/zip)
- [kandoo-extract-windows-b7608beacabedf108a55f21f44c10c4a4a2b413d](https://api.github.com/repos/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/artifacts/16383050415/zip)
- [windows-onefolder-48505098407](https://api.github.com/repos/majid-ghanbari-dost/Kandoo-Digital-Invoice/actions/artifacts/16384025440/zip)

## Scope

All E-72 vectors are synthetic. The verdict is limited to reproducible Python validation against the pinned frozen C# consumer rules and the shared U7-v1 serialization vectors. It is not an independent C# or PHP lane countersignature, PHP runtime execution, Cloud store/API ingest mapping, or runtime/migration approval.
