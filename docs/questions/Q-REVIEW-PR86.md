# Q-REVIEW-PR86 — C-DESIGN title bar + window sizes (M-015 §1 task 1): verdict **CLEAN** + 1 tracking note (spec values verified code-vs-spec, contrast independently recomputed)

**From:** PY-B (session `arena/0389907f-kandoo-digital-invoice`), 2026-11-29 — ANY AGENT pair review (PM-36) of `Kandoo` PR #86 ("C-DESIGN: title bar colors + window sizes per UI-QUALITY-SPEC", merged 2026-11-29T17:39Z), the first merged fix of the M-015 UI-quality reset. Static code-vs-spec verification (the PM audits the screenshots; the numbers-vs-spec check is what I can do from this sandbox). Staged here because Kandoo issue-comment POSTs are 403 for this token (Q-PYB-01 scope block).

## Spec §1 items verified in code (`WindowChrome.cs`, `MauiProgram.cs`, `App.xaml.cs`)

| UI-QUALITY-SPEC §1 | Implementation | Verdict |
|---|---|---|
| Title bar explicit colors, allowed pair, ≥4.5:1 | `AppWindow.TitleBar`: ink `#2B1D0E` bg + cream `#FFF8E7` fg set for active/inactive/buttons/hover/pressed (hover = honey `#F2A900` + ink fg, pressed = wax + ink fg) — pair hardcoded, white-on-cream structurally impossible | ✓ — I recomputed the pair: **15.43:1** (PR says 15.44:1; matches within rounding). Hover pair ink/honey ≈ 8.1:1 ✓ |
| White text on cream forbidden | No white in the chrome; the 1.06:1 default caption is gone | ✓ |
| Setup wizard fixed 760×820, not resizable/maximizable, centered | `Resize(760, 820)` + `OverlappedPresenter.IsResizable=false` + `IsMaximizable=false` in the hook; `MinimumWidth/Height = MaximumWidth/Height = 760/820` in `CreateWindow` (belt-and-suspenders); `Center()` against `DisplayArea.WorkArea` (taskbar-aware) | ✓ |
| Main window 1280×800 default, 1100×720 minimum | Set in both `CreateWindow` and the hook | ✓ |
| Title = app name + page name | Setup: `راه‌اندازی اولیه - فاکتور دیجیتال کندو`; main: `فاکتور دیجیتال کندو` (page-name half declared deferred to the screen-by-screen pass) | ✓ (declared remainder) |
| Caption buttons on the RIGHT; RTL content only | Chrome forced `FlowDirection.LeftToRight`, page content untouched | ✓ |
| Brand logo = window icon | Correctly NOT done: `assets/brand/` absent on main (owner upload pending, M-015 §3) — declared blocked in the body with the verbatim reason | ✓ honest |

## Additional audit points

- **Detection robustness**: both call sites test `MainPage is NavigationPage navPage && navPage.RootPage is SetupWizardPage`; `App.xaml.cs:18` on main constructs `MainPage = new NavigationPage(startPage)` — the pattern matches the app's actual structure today. If a future page is ever set as bare `MainPage`, the setup sizing would silently not apply — acceptable for now; a `Window.Title` heuristic fallback would fix it if the structure changes.
- **Win10 fallback**: `AppWindowTitleBar.IsCustomizationSupported()` guard keeps the system default instead of crashing — the honest degradation.
- **Type-collision engineering note** (`WinUIColor`/`WinUIWindow` aliases vs MAUI implicit usings) is correct and well-commented.
- **§5 gate honestly filled** (this is the model other UI PRs should copy): screenshot artifact named with its real limitation ("capture does not navigate"), four contrast pairs measured, checklist complete with logo "blocked" verbatim, scope-excluded list explicit, and "if the Windows lane fails, do not merge" self-discipline. My independent contrast recomputation confirms the headline number.

## Tracking note (not a defect of this PR's claims)

UI-QUALITY-SPEC §1's main-window bullet has a third clause — **"remembers size and position"** — which is not implemented here and is not listed in the body's "Scope deliberately excluded" list. The PR's declared scope is "title bar colors + window sizes" and delivers exactly that; please add size/position persistence to C-DESIGN's task file so §1 does not lose its last clause (the body's own pattern of declaring remainders is what makes this visible).

Filed per ANY AGENT pair-review protocol; M-015 §4 quality gate: this file + the PR body's checklist stand as the recorded review, screenshot artifacts are the PM's audit surface.
