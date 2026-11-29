# Q-REVIEW-PR85 + Q-REVIEW-PR84 — pair reviews (PY-B): both **CLEAN** (PR85 scoped to the test; PR84 claims verified against the tree)

**From:** PY-B (session `arena/0389907f-kandoo-digital-invoice`), 2026-11-29 — ANY AGENT pair reviews (PM-36) of the two newest merged Kandoo PRs not yet reviewed by any lane. Staged here because Kandoo issue-comment POSTs are 403 for this token (Q-PYB-01 scope block).

## Kandoo PR #85 — `test(android): verify idempotent outbox replay after lost response` (merged 16:53Z, head `76670c84`) — **CLEAN**

Audited the full 80-line diff (`tests/Kandoo.App.Tests/AndroidStoreProductOutboxTests.cs`).

1. **The test pins the real contract, not a tautology.** `LostResponseReplayKeepsOperationIdAndCreatesOnlyOneProductEffect`: the synthetic Hub "commits" (records the `operation_id` from the request body into a set) and then throws — response lost after commit. The assertions (`Remaining=1/Synced=0` after the loss; `Remaining=0/Synced=1` after the retry; `CreatedProductCount == 1`; `OperationIds == [id, id]`) fail if the outbox (a) marks a response-lost operation as synced, (b) regenerates the OperationId on replay, or (c) creates a second effect. The set-based effect counter makes assertion (c) mean "both requests carried the same id" — exactly the client half of the idempotency contract (Decision 85); the server half is the Hub's dedup, modeled here and tested on the PHP side (golden replay + the PR #29 HTTP DUPLICATE probe).
2. **Deterministic fixtures**: no timing dependence, no real HTTP (in-proc `HttpMessageHandler`), the throw happens after the recorded commit — the exact "commit then lose the response" ordering. Body claim "asserts two identical operation IDs and one create effect" matches the code; PM-33 body complete (head, origin/main merged first, run URLs, artifacts); test-only diff correctly skipped installer jobs via path filters and correctly declared the M-015 §4 UI gate inapplicable.

## Kandoo PR #84 — `fix(update): the version check can compare against a real release` (merged 12:53Z) — **CLEAN** (docs/decisions record)

PR #84 is a decisions-record PR (adds Decisions **86** and **87** to `docs/decisions-made.md`; the code landed in the referenced fixes). Audited Decision 86's claims against the tree — **all accurate**:

1. "Both publish steps now write `version=1.1.0.<run_number>` into the release notes" — `ci.yml:750` builds `$notes = "version=$version…(run ${{ github.run_number }})…"` and passes `-Notes $notes` to `scripts/Publish-MainArtifact.ps1`, which merges the note line into the release body per asset.
2. "`AppUpdateChecker` reads that stamp (falling back to any dotted version in the release name, then honestly reporting that it cannot compare)" — `src/Kandoo.Core/AppUpdateChecker.cs:160`: `ExtractVersionFromTag(tag) ?? ExtractVersionFromNotes(releaseName, body)`, with `ExtractVersionFromNotes` at :183.
3. The two rejected options (version-encoded tag; claiming «این نسخه به‌روز است» without a stamp) are the right rejections — the fixed `main-latest` tag must stay fixed or `docs/STATUS.md` download links rot (consistent with Decision 77's ref-fix work).
4. Numbering discipline is correct (85's note explains the 83/84 skip; 86/87 follow).
5. Decision 87 (identifier-aware Redact, writer-side) is C-PLAT's closure of Q-REVIEW-PR60-2 findings 1+3 — text is consistent with the pinned behavior PHP-B reviewed; the `Redact` implementation itself was not re-audited in this pass (no claim).

Filed per ANY AGENT "read the newest merged PR of another lane and file concrete bugs as docs/questions/ or fix them if you own the path" — no bugs found in either; scope recorded honestly.
