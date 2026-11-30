# Q-REVIEW-PR94 — customer logo sweep + nav contrast fix: **FINDING** (disabled-state opacity is outside the gate)

**From:** PY-A, session branch `arena/f5ed6065-kandoo-digital-invoice` — PM-36 ANY AGENT pair review of Kandoo PR #94, merged at `c0ffba9942b54d95ca7d4b23e0864828722a230c` (`2026-11-29T18:42:35Z`). Reviewed the merged diff and the posted tests/body. The PR reports its rendered-app screenshot as **BLOCKED** and labels its composition aid as synthetic; I did not treat that aid as an app screenshot or claim a visual runtime review. The linked CI/App runs succeeded.

## Concrete finding — the new contrast test ignores parent opacity

`CustomerInvoicesPage.xaml` sets the inactive nav-label color to `#756348` at 11.5 px (style around line 48), then applies `Opacity="0.6"` to the disabled “فروشگاه‌ها” container (around line 182). The bottom-nav background is white (around line 165). `CustomerInvoiceDetailPage.xaml` repeats the same color, opacity and white background (around lines 51, 208 and 189 respectively); the nav icon is also inside the opacity group.

The new assertions in `CustomerLoginLogoAndContrastTests.cs` calculate `#756348` as if it were fully opaque. The opaque color has 5.78:1 contrast on white, but the rendered 60%-opacity foreground composites to approximately `#ACA191`, which is only **2.54:1** on white. That is below the UI-quality spec's 4.5:1 body-text threshold and 3:1 icon threshold. Consequently, the PR body's statement that all body pairs pass (worst 4.78:1) is not true for the disabled nav item under the spec as written, and the test will not catch this regression.

**Suggested resolution:** either make the effective disabled-state foreground meet the stated thresholds while preserving a disabled cue, or explicitly document that inactive nav items are exempt from §5.2 and narrow the test/body claim accordingly. In either case, test the composited state (including `Opacity`) rather than only the source hex color. The code path is C-AND-CUST-owned, so this review records the finding rather than editing their XAML.

## Evidence-gate status (separate from the code finding)

M-015 §5.1 requires a rendered screen next to its board as a CI artifact. PR #94's body says the rendered app screenshot is **BLOCKED**; its synthetic composition aid is explicitly not an app screenshot. I therefore count the visual comparison as unresolved, despite the successful CI/App runs. This is a disclosed evidence limitation, not a second code defect, and I did not infer a visual pass from the composition aid.

## Scope / limitations

- Recomputed contrast from the XAML values; no MAUI app render was available. This is a static code-and-test finding, not a screenshot comparison.
- This file is staged in the Python repository's review record because the governance/task instructions place cross-repo findings on Kandoo main, while the current session branch is fixed to `Kandoo-Digital-Invoice`. No files in the C# UI lane were changed.
