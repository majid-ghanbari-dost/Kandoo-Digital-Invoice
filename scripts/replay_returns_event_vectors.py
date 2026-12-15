"""Replay the returns-event parity vectors (PRODUCT-LOGIC §3/§8/§13).

Default mode replays vectors/returns-event-parity-v1.json against the in-repo
executable reference (kandoo_invoice_events.InvoiceEventLog, injected clock).
The vectors pin the PO-approved rule semantics (cancel/return are new events,
never deletion or edit; no display number before issue; switch-OFF sales get no
SMS; accounting derived from events) and carry PROPOSED labels on the derived
status names, arithmetic conventions and error codes.

Exit code 0 = every vector passed; 1 = at least one mismatch; 2 = load error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kandoo_invoice_events import InvoiceEventLog  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from replay_customer_otp_vectors import _resolve, _subset  # noqa: E402

DEFAULT_VECTORS = ROOT / "vectors" / "returns-event-parity-v1.json"


class _Harness:
    """One scenario's deterministic log: injected clock, read-only inspection
    projections over the append-only stream."""

    def __init__(self, clock_unix: int) -> None:
        self.now = clock_unix
        self.log = InvoiceEventLog(clock=lambda: self.now)

    def dispatch(self, op: str, args: dict[str, Any]) -> dict[str, Any]:
        log = self.log
        if op == "draft_invoice":
            return log.draft_invoice(**args)
        if op == "issue_invoice":
            return log.issue_invoice(**args)
        if op == "sms_sent":
            return log.sms_sent(**args)
        if op == "invoice_viewed":
            return log.invoice_viewed(**args)
        if op == "record_payment":
            return log.record_payment(**args)
        if op == "cancel_invoice":
            return log.cancel_invoice(**args)
        if op == "record_return":
            return log.record_return(**args)
        if op == "invoice_view":
            return log.invoice_view(**args)
        if op == "store_sales":
            return log.store_sales(**args)
        if op == "event_count":
            events = log.events(args["invoice_id"])
            return {"status": "OK", "count": len(events)}
        if op == "event_types":
            events = log.events(args["invoice_id"])
            return {"status": "OK", "event_types": [e["event_type"] for e in events]}
        if op == "event_payload":
            for event in log.events(args["invoice_id"]):
                if event["seq"] == args["seq"]:
                    return {"status": "OK", "payload": event["payload"]}
            return {"status": "ERROR", "error": "unknown_seq"}
        raise ValueError(f"unknown vector op: {op}")


def replay_engine(vectors: dict[str, Any]) -> list[dict[str, Any]]:
    """Run every scenario against the in-repo reference; return failure rows."""
    failures: list[dict[str, Any]] = []
    setup = vectors["setup"]
    for scenario in vectors["scenarios"]:
        harness = _Harness(setup["clock_unix"])
        ctx: dict[str, Any] = dict(setup)
        for step in scenario["steps"]:
            resolved_args = _resolve(step.get("args", {}), ctx)
            try:
                actual = harness.dispatch(step["op"], resolved_args)
            except Exception as exc:  # noqa: BLE001 — report, never crash a parity run
                failures.append({"scenario": scenario["id"], "step": step["id"],
                                 "problem": f"{type(exc).__name__}: {exc}"})
                break
            expect = _resolve(step.get("expect", {}), ctx)
            problems = _subset(expect, actual)
            if problems:
                failures.append({"scenario": scenario["id"], "step": step["id"],
                                 "problem": "; ".join(problems), "actual": actual})
                break
            for name, field_path in (step.get("capture") or {}).items():
                ctx[name] = actual[field_path]
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vectors", type=Path, default=DEFAULT_VECTORS)
    args = parser.parse_args(argv)
    try:
        vectors = json.loads(args.vectors.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"vector load error: {type(exc).__name__}: {exc}")
        return 2
    total = len(vectors["scenarios"])
    failures = replay_engine(vectors)
    if failures:
        print(f"PARITY FAIL (in-repo reference log): {total - len(failures)}/{total} scenarios passed")
        for row in failures:
            print(f"  {row['scenario']} / {row['step']}: {row['problem']}")
        return 1
    print(f"PARITY PASS (in-repo reference log): {total}/{total} scenarios")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
