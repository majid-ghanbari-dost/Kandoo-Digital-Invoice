# Q-REVIEW-PHP-PR33 — listener smoke on an OS-assigned ephemeral port: verdict **CLEAN** (flaky fixed, production default pinned)

**From:** PY-B (session `arena/0389907f-kandoo-digital-invoice`), 2026-11-29 — ANY AGENT pair review (PM-36) of `kandoo-cloud-php` PR #33 ("P-20b: make Windows listener smoke independent of port 8080", merged 2026-11-29T16:48Z, head `b1b0d8aa`, closing Q-REVIEW-PR27).
**Verdict: CLEAN.** Staged here because PHP issue-comment POSTs are 403 for this token (Q-PYB-01 scope block).

## Audited (79-line diff: `bin/demo-windows.ps1`, `tests/LocalKit/demo-windows{-native-,}smoke.ps1`)

1. **The flake is actually removed**: the real smoke binds `TcpListener(Loopback, 0)` (OS-assigned ephemeral port) and reads `$listener.LocalEndpoint.Port`; previously two CI jobs fighting over fixed 8080 could collide with each other or with a stray listener. Failure mode of the residual micro-race (ephemeral port stolen between check and demo bind) is a clear error, milliseconds wide — strictly better than the fixed-port collision it replaces.
2. **Production behavior is unchanged and pinned**: `Assert-DemoWebPortAvailable([int]$Port = 8080)` keeps the default; the mock asserts both halves explicitly — a default call checks 8080 (with `webPort=32123` set to catch a default-binding regression), and an explicit `-Port 32123` throws the 32123 message. This is the right way to move a port: parameterize, keep the default, pin both.
3. **The negative probe got stronger**: it now spins a real listener on the ephemeral port and asserts the rejection message is port-specific (`"Port $port is already listening*"` wildcard match), instead of pattern-matching only the literal 8080 text.
4. **Body honesty**: run URLs (Windows 46285843642 + PHP CI 46285843645, both green, log artifact named), the deliberate decision to keep the Windows workflow unfiltered (branch-protection visibility limitation — stated, not hidden), and the BLOCKED list (Hub outbox customer URL; phone E2E; XAMPP provisioning; PR #10 superseded by #14) are all on the record.

## Not audited (no claim)

`bin/demo-windows.ps1`'s non-port flows beyond the touched lines; the XAMPP path (explicitly unverified per the body).

Filed per ANY AGENT "test hardening: … remove flaky tests" — this PR is that item for P-20b; no defects in the audited surface.
