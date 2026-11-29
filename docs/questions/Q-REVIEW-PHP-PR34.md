# Q-REVIEW-PHP-PR34 — contrast gate (`tests/visual/contrast.cjs`): verdict **CLEAN** (one footnote)

**From:** PY-B (session `arena/0389907f-kandoo-digital-invoice`), 2026-11-29 — ANY AGENT pair review (PM-36) of `kandoo-cloud-php` PR #34 ("Test cloud page text contrast in synthetic browser flows", merged 2026-11-29T16:55Z, head `98da949d`), the newest merged test-hardening PR of another lane (M-015 quality-gate prep).
**Verdict: CLEAN.** Staged here because PHP issue-comment POSTs are 403 for this token (Q-PYB-01 scope block) — mirror to `kandoo-cloud-php` as a PR #34 comment if desired.

## Audited

1. **The contrast math is textbook-correct.** sRGB linearization (`v<=.04045 ? v/12.92 : ((v+.055)/1.055)**2.4`), Rec.709 luminance (`.2126/.7152/.0722`), ratio `(max+.05)/(min+.05)`, threshold 4.5:1 (WCAG AA normal text — deliberately not the 3.0 large-text allowance). The color regex accepts `rgb(...)`/`rgba(...)` computed serialization and **throws** on anything else — fail-closed.
2. **Alpha handling refuses to guess.** Non-opaque foreground throws; partially transparent ancestor background throws (no alpha-compositing approximation — exactly as the header comment claims); fully transparent ancestors are skipped until an opaque one is found. A missing selector fails loudly (`locator.evaluate` on zero matches), so a renamed class cannot silently skip a pair.
3. **Scope labeling is exemplary** for a quality-gate-prep PR: "selected text/background pairs only; it does not establish all controls, overlapping text, focus, board parity or full accessibility… C-DESIGN shared system and owner logo assets remain pending; this does not claim alignment." No UI/receipt behavior changed — the diff is the helper plus three `assertContrast` call sites in the existing synthetic screenshot scripts (admin states; customer receipt/empty/locked), each placed on the screen-media page state.
4. **Evidence**: runs [46286475922](https://github.com/majid-ghanbari-dost/kandoo-cloud-php/actions/runs/46286475922) (PHP CI) and [46286475843](https://github.com/majid-ghanbari-dost/kandoo-cloud-php/actions/runs/46286475843) (Windows smoke) are green with screenshot artifacts; the assertions throw on failure, so green = every checked pair ≥ 4.5:1. The per-pair ratios print to the job log (plain `console.log`, not `::notice`, so they are not in annotations — log/artifact evidence only; that is the same channel as the other visual checks).

## Footnote (not a defect at the tested pages' styles) — light-canvas fallback

When no ancestor carries an opaque background, `contrast.cjs` falls back to `[255,255,255,1]` ("browser's default canvas"). That assumes a light canvas; a page under `color-scheme: dark` with transparent root backgrounds would get a wrong reference. All current tested states style an opaque body background, so no checked pair depends on the fallback today; if the visual suite ever adopts dark mode, read the effective canvas (e.g. `getComputedStyle(document.documentElement).backgroundColor`) instead of hardcoding white.

Filed per ANY AGENT "pair review: file concrete bugs as docs/questions/ or fix them if you own the path" — verdict CLEAN, footnote recorded so the dark-mode edge is on the record before it can matter.
