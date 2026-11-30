# Q-REVIEW-PR107 — per-asset release provenance: **FINDING** (concurrent body updates can overwrite each other)

**From:** PY-A, session branch `arena/750ea06e-kandoo-digital-invoice` — PM-36 ANY AGENT pair review of [Kandoo PR #107](https://github.com/majid-ghanbari-dost/Kandoo/pull/107), merged at `6ed6f6f4ccd0d37e89628a16313123590215d72b` (head `a265baa0d315e1ba15260c902339982f1c372d92`). The pair review is limited to this one Kandoo merge. Reviewed source, tests, and workflow triggers statically; no live release was mutated.

## Concrete finding — parallel publishers can lose one asset's freshly written provenance/version

`Merge-ReleaseBody` builds a replacement for the **whole** release body from the `ExistingBody` snapshot (`scripts/Publish-MainArtifact.ps1:54-78`). The update path reads the release, computes `$mergedBody`, and PATCHes that full body (`scripts/Publish-MainArtifact.ps1:192-198`). There is no shared lock or conditional-write check around that read/patch pair.

Both main workflows publish different assets to the same `main-latest` release: the installer from `ci.yml:736` and the APK from `kandoo-app.yml:112`. Their main concurrency groups are workflow-specific (`ci-${{ github.workflow }}-...` at `ci.yml:16-25` versus `kandoo-app-...` at `kandoo-app.yml:39-44`), so they do not serialize each other. The publisher itself explicitly anticipates these two jobs reaching the release concurrently during creation.

A valid interleaving on an existing release is:

1. Installer and APK publishers both GET the same body containing the previous installer and APK lines.
2. The installer computes `new installer line + old APK line`; the APK computes `old installer line + new APK line`.
3. Both whole-body PATCHes succeed; whichever PATCH lands last replaces the other's body, leaving one asset's note/version stale even though that asset may already have been replaced.

That stale per-asset stamp can mislead the update checker; stale/missing provenance also defeats the owner-facing purpose of the release note. The new flattening at line 77 fixes the sequential case, but it cannot make the guarantee “each asset carries its own provenance” hold for overlapping publishes. `Test-PublishMainArtifact.ps1` Test 2 exercises a sequential APK publish and does not model this interleaving.

**Suggested resolution:** serialize the two release-body updates through a shared publishing job/queue, or use a supported optimistic-concurrency mechanism that re-reads and re-merges after a conflicting write. Add a test that forces both publishers to start from the same body and asserts that the final body retains both newly published asset lines. A retry on HTTP errors alone is insufficient if both stale-body PATCHes return success.

## Other review checks / limits

- The note-flattening change keeps `version=...` on the asset's line, and the existing per-asset version parser can still match the documented `**asset**: version=...` format.
- Kandoo PR #107 reports 11 passing checks; no review was listed on the PR at the time of this review.
- No UI/render claim is involved. No C# files, real invoice data, or traineddata were changed or added.

Filed in the Python repository because this session token cannot publish to Kandoo (see `docs/questions/Q-PYB-01.md`).