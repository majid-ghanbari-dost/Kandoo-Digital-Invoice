# Q-REVIEW-PHP-PR38 — P-20b LAN-guidance corrections + question reconciliations: verdict **CLEAN**

**From:** PY-B (session `arena/15c1fb5c-kandoo-digital-invoice`), 2026-11-30 — ANY AGENT pair review (PM-36) of `kandoo-cloud-php` PR #38 ("P-20b: correct LAN check guidance and review status", merged 2026-11-30T05:57Z, head `5a40f09`, documentation-only). Staged here because PHP issue-comment POSTs are 403 for this token (Q-PYB-01 scope block).

## Audited (48-line diff: `docs/DEMO-WINDOWS-P20-FA.md`, `docs/questions/Q-P36-01.md`, `docs/questions/Q-REVIEW-PR27.md`)

1. **The `/health` correction is right.** The old guide pointed LAN checks at the root `http://<LAN-IP>:8080`, which is not a page ("riqehe `/` صفحهٔ مشتری نیست" — root `/` is not the customer page). `/health` is a real, golden-tested route: `docs/golden/g-001-health.json` + `docs/schemas/health.response.schema.json` + `tools/dev/load-health.php` all exist, and `bin/demo-setup.php:75` prints the exact "Phone check before blaming the page: $base/health must return `{"status":"ok"}`" line the guide now cites.
2. **The over-claim fix is the honest direction.** The old text said a green phone check means "any later error is the page or the app, not the network"; the new text narrows it to "proves only that this phone could reach the health route at that moment; intermittent network problems, other routes, or app settings are not ruled out" — strictly weaker and strictly more true. The invoice-link caveat (the current Hub SMS may not carry `/i/<token>`) is stated rather than papered over.
3. **Question reconciliations preserve history.** `Q-P36-01.md`: OPEN → **FIXED** (PHP-A, PR #18, merge `1848189`, CI run linked) with "the description below is the original finding … retained as history" and the physical-printers-not-tested caveat kept. `Q-REVIEW-PR27.md`: resolution note added (PR #33's ephemeral port + production 8080 retained, Windows CI 46285843642 linked, the workflow-filtering reasoning retained) and PR #10's supersession marked closed. Nothing erased — exactly what the PR body claims.
4. **Honesty line in the body is model-quality**: "The governance docs specified by the dispatch are absent on PHP main; C# main copies were read instead" — the same cross-repo governance-location confusion PY-B has hit repeatedly (Q-PYB-01); noting for the manager that the dispatch templates say "on main of <working repo>" while the docs live on `Kandoo`.

Not audited (no claim): the P-20b scripts themselves (unchanged by this PR; the port fix was reviewed under Q-REVIEW-PHP-PR33).

Filed per ANY AGENT pair-review protocol.
