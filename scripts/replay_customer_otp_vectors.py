"""Replay the customer-OTP parity vectors (PRODUCT-LOGIC §5) for parity checks.

Default mode replays vectors/customer-otp-parity-v1.json against the in-repo
executable reference (deterministic factories: every code is 000000, challenge
ids ch-1.., tokens tok-1.., fixed clock advanced only by advance_seconds steps).

``--base-url`` mode replays the surface=http steps against a live customer-API
implementation using the PROPOSED wire mapping documented in the vector file's
harness_contract; surface=engine steps are reported as non-HTTP arrange steps
the implementation must satisfy through its own fixtures.

Exit code 0 = every vector passed; 1 = at least one mismatch; 2 = load error.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kandoo_customer_otp import CustomerOtpEngine, OtpPolicy  # noqa: E402

DEFAULT_VECTORS = ROOT / "vectors" / "customer-otp-parity-v1.json"

# PROPOSED mapping of engine outcomes to the customer-API vocabulary.
HTTP_CODES = {
    "OTP_SENT": 201,
    "DUPLICATE": 200,
    "OK": 200,
    "REVOKED": 200,
    "GENERIC": 200,          # PROPOSED: §5 "generic reply" is not in the API proposal yet
    "INVALID": 400,
    "UNAUTHENTICATED": 401,
    "NOT_FOUND": 404,
    "RATE_LIMITED": 429,
}


def _resolve(value: Any, ctx: dict[str, Any]) -> Any:
    if isinstance(value, str):
        out = value
        for key, val in ctx.items():
            out = out.replace("{{" + key + "}}", str(val))
        return out
    if isinstance(value, dict):
        return {k: _resolve(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve(v, ctx) for v in value]
    return value


def _subset(expect: Any, actual: Any, path: str = "$") -> list[str]:
    """Objects are required subsets; arrays and scalars compare exactly."""
    problems: list[str] = []
    if isinstance(expect, dict):
        if not isinstance(actual, dict):
            return [f"{path}: expected object, got {type(actual).__name__}"]
        for key, sub in expect.items():
            if key not in actual:
                problems.append(f"{path}.{key}: missing")
            else:
                problems.extend(_subset(sub, actual[key], f"{path}.{key}"))
        return problems
    if expect != actual:
        problems.append(f"{path}: expected {expect!r}, got {actual!r}")
    return problems


class _EngineHarness:
    """One scenario's deterministic engine: fixed code/token/challenge
    factories and an injectable clock moved only by advance_seconds."""

    def __init__(self, policy_overrides: dict[str, Any], clock_unix: int) -> None:
        base = OtpPolicy()
        fields = {name: getattr(base, name) for name in base.__dataclass_fields__}
        fields.update(policy_overrides or {})
        self.now = clock_unix
        self._challenge_seq = 0
        self._token_seq = 0
        self.engine = CustomerOtpEngine(
            OtpPolicy(**fields),
            clock=lambda: self.now,
            code_factory=lambda phone, seq: "000000",
            token_factory=self._next_token,
            challenge_factory=self._next_challenge,
        )

    def _next_challenge(self) -> str:
        self._challenge_seq += 1
        return f"ch-{self._challenge_seq}"

    def _next_token(self) -> str:
        self._token_seq += 1
        return f"tok-{self._token_seq}"

    def dispatch(self, op: str, args: dict[str, Any]) -> dict[str, Any]:
        engine = self.engine
        if op == "register_invoice":
            return engine.register_invoice(**args)
        if op == "register_print_only_invoice":
            return engine.register_print_only_invoice(**args)
        if op == "notification_sent":
            return engine.notification_sent(**args)
        if op == "open_fixed_link":
            return engine.open_fixed_link()
        if op == "request_code":
            return engine.request_code(**args)
        if op == "verify_code":
            return engine.verify_code(**args)
        if op == "logout":
            return engine.logout(**args)
        if op == "list_invoices":
            return engine.list_invoices(**args)
        if op == "invoice_detail":
            return engine.invoice_detail(**args)
        if op == "admin_reset_counter":
            return engine.admin_reset_counter(**args)
        if op == "code_budget":
            return {"status": "OK", "budget": engine.code_budget(args["phone"])}
        if op == "wrong_entries":
            return {"status": "OK", "count": engine.wrong_entries(args["phone"])}
        if op == "is_verified_device":
            return {"remembered": engine.is_verified_device(args["phone"], args["device"])}
        if op == "advance_seconds":
            self.now += int(args["seconds"])
            return {"status": "OK"}
        raise ValueError(f"unknown vector op: {op}")


def replay_engine(vectors: dict[str, Any]) -> list[dict[str, Any]]:
    """Run every scenario against the in-repo reference; return failure rows."""
    failures: list[dict[str, Any]] = []
    setup = vectors["setup"]
    for scenario in vectors["scenarios"]:
        harness = _EngineHarness(scenario.get("policy_overrides") or {}, setup["clock_unix"])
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


def replay_http(vectors: dict[str, Any], base_url: str) -> list[dict[str, Any]]:
    """Replay surface=http steps against a live customer-API implementation."""
    failures: list[dict[str, Any]] = []
    setup = vectors["setup"]
    http_ops = {
        "request_code": ("POST", "/v1/customer/otp/challenges"),
        "verify_code": ("POST", "/v1/customer/otp/challenges/{challenge_id}/verify"),
        "list_invoices": ("GET", "/v1/customer/invoices"),
        "invoice_detail": ("GET", "/v1/customer/invoices/{store_id}/{invoice_id}"),
        "logout": ("DELETE", "/v1/customer/session"),
    }
    for scenario in vectors["scenarios"]:
        ctx: dict[str, Any] = dict(setup)
        for step in scenario["steps"]:
            if step.get("surface") != "http":
                continue  # non-HTTP arrange step: the implementation's fixtures
            op = step["op"]
            method, template = http_ops[op]
            resolved_args = _resolve(step.get("args", {}), ctx)
            path = template.format(**resolved_args)
            body = None
            headers = {"content-type": "application/json"}
            if op == "request_code":
                body = {"phone": resolved_args["phone"]}
                headers["x-kandoo-device"] = resolved_args["device"]
                if resolved_args.get("idempotency_key"):
                    headers["idempotency-key"] = resolved_args["idempotency_key"]
            elif op == "verify_code":
                body = {"code": resolved_args["code"]}
                headers["x-kandoo-device"] = resolved_args["device"]
            elif op in ("list_invoices", "invoice_detail", "logout"):
                headers["authorization"] = f"Bearer {resolved_args['token']}"
            request = urllib.request.Request(
                base_url.rstrip("/") + path,
                data=json.dumps(body).encode() if body is not None else None,
                headers=headers, method=method,
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    payload = json.loads(response.read().decode() or "{}")
            except urllib.error.HTTPError as exc:
                status = exc.code
                try:
                    payload = json.loads(exc.read().decode() or "{}")
                except Exception:  # noqa: BLE001
                    payload = {}
            expect = _resolve(step.get("expect", {}), ctx)
            problems = []
            wanted_http = HTTP_CODES.get(str(payload.get("status")))
            if wanted_http is not None and status != wanted_http:
                problems.append(f"http: expected {wanted_http}, got {status}")
            problems.extend(_subset(expect, payload))
            if problems:
                failures.append({"scenario": scenario["id"], "step": step["id"],
                                 "problem": "; ".join(problems), "actual": payload})
                break
            for name, field_path in (step.get("capture") or {}).items():
                ctx[name] = payload[field_path]
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vectors", type=Path, default=DEFAULT_VECTORS)
    parser.add_argument("--base-url", default=None,
                        help="replay surface=http steps against a live customer API")
    args = parser.parse_args(argv)
    try:
        vectors = json.loads(args.vectors.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"vector load error: {type(exc).__name__}: {exc}")
        return 2
    total = len(vectors["scenarios"])
    if args.base_url:
        failures = replay_http(vectors, args.base_url)
        mode = f"http against {args.base_url}"
    else:
        failures = replay_engine(vectors)
        mode = "in-repo reference engine"
    if failures:
        print(f"PARITY FAIL ({mode}): {total - len(failures)}/{total} scenarios passed")
        for row in failures:
            print(f"  {row['scenario']} / {row['step']}: {row['problem']}")
        return 1
    print(f"PARITY PASS ({mode}): {total}/{total} scenarios")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
