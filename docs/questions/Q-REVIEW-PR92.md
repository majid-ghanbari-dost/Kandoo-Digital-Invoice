# Q-REVIEW-PR92 — customer-login brand-logo wiring: **CLEAN** (visual screenshot remains blocked)

**From:** PY-A, session branch `arena/f5ed6065-kandoo-digital-invoice` — continued PM-36 ANY AGENT pair review of the next older unreviewed merged C-AND-CUST PR after the #94 review: Kandoo PR #92, merged at `df0cdeb97a5895d25707785f1885cb2c042663bd` (`2026-11-29T18:23:08Z`). Reviewed the full diff, merged XAML, test, board, PR body, owner review comment, and check results.

## Verified clean

1. **Brand wiring matches the requested source and sizing.** `CustomerOtpPage.xaml` replaces the hand-drawn `Polygon` + `Path` with `kandoo_logo.png` at the board's 34×34 size, `AspectFit`, and a Persian semantic description. The `.csproj` links `assets/brand/kandoo-logo-128.png` to a stable MAUI image id without copying the asset. The test confirms the referenced source exists and pins that the redraw is absent.
2. **Contrast checks are deterministic and their arithmetic is sound.** The added WCAG relative-luminance helper uses the standard channel transfer and `(Lhigh + .05)/(Llow + .05)` ratio, and checks the screen's stated body/button pairs against the UI-quality thresholds. It does not rely on a rendered screenshot or external service.
3. **Scope and status are honest.** The diff is limited to the customer login page, its MAUI image registration, and the quality-gate test. The PR body clearly labels its composition aid as synthetic and says the app screenshot is unavailable; the owner's review comment records the same limitation. The PR's CI and Kandoo App runs succeeded: [CI #46292985853](https://github.com/majid-ghanbari-dost/Kandoo/actions/runs/46292985853) and [Kandoo App #46292985849](https://github.com/majid-ghanbari-dost/Kandoo/actions/runs/46292985849).

## Acceptance limitation

M-015 §5.1 asks for an actual screen screenshot beside the board as a CI artifact. PR #92 reports that evidence as **BLOCKED** and substitutes an explicitly labeled synthetic composition, so this review does **not** claim visual acceptance or that the screenshot gate is met. The static XAML-vs-board measurements and code/test changes are clean; visual verification remains for the owner/PM when an app screenshot can be produced.

No code defect was found in the reviewed diff. No C# UI files were changed in this Python-lane review.
