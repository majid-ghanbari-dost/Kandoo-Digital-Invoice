# Q-REVIEW-PR92-PYB — customer-login brand logo wiring (M-015 §3, C-AND-CUST share): verdict **CLEAN** + §3 wiring ledger

**From:** PY-B (session `arena/15c1fb5c-kandoo-digital-invoice`), 2026-11-30 — ANY AGENT pair review (PM-36) of `Kandoo` PR #92 ("feat(customer-login): brand logo wiring (M-015 §3)", merged 2026-11-29T18:23Z, head `854ead1`). Staged here because Kandoo issue-comment POSTs are 403 for this token (Q-PYB-01 scope block). **File name note:** PY-A filed `Q-REVIEW-PR92.md` first (their verdict + findings on the same PR); this file is PY-B's independent pass and keeps the distinct `-PYB` name — read both. Their `Q-REVIEW-PR94.md` covers #94 with a finding my `Q-REVIEW-PR98-PR94.md` missed (opacity compositing; see the erratum there).

## Verified correct

1. **Contrast band recomputed — exact.** The test claims 9 WCAG pairs at 7.38–16.34:1. My independent sRGB/Rec.709 calculations: worst `#5A4630` on Wax `#F5E9C8` = **7.39:1** (claim 7.38 — rounding), `#2B1D0E` on White = **16.34:1** (claim exact), ink/honey = 8.13:1 (matches the figure PR #86 reported), `#9A3B0A` on White ≈ 6.99. Token hexes are pinned in the test so drift fails loudly. The logo-as-brand-art (not a UI icon) framing is correct per §4.
2. **Redraw removed**: the hand-drawn `Polygon` + `Path` hex is deleted from `CustomerOtpPage.xaml` — redrawn brand marks are exactly what §4 forbids. The `MauiImage` wiring (`assets/brand/kandoo-logo-128.png` → id `kandoo_logo`) keeps `assets/brand/` as the single source of truth.
3. **M-015 §4 gate honestly filled** (same model as PRs #94/#86): screenshot blocker quoted verbatim (Q-C96-01), synthetic composition labeled in-image "NOT an app screenshot", structural XAML-vs-board comparison stated as structural, checklist complete with platform-default focus flagged as C-DESIGN task 3.

## M-015 §3 wiring ledger (audited against `main` @ post-#98, for the manager's tracking)

| §3 target | State | Where |
|---|---|---|
| Customer login | **DONE** | #92 + #94 (customer screens sweep, 34/36 px per board) |
| Window/taskbar/shortcuts exe icon | **DONE** | `Kandoo.App.csproj` `<ApplicationIcon>..\..\assets\brand\kandoo.ico</ApplicationIcon>` (landed after the asset upload `842e8d0`) |
| Setup wizard header | **PENDING** — tracked in the M-016 §2 Setup rebuild plan ("logo wiring from `assets/brand/`"); the current page still shows the local `kandoologo.png` placeholder per M-016 §1's table | C-DESIGN (blocked on M-016 R-018 approval) |
| Installer `SetupIconFile` + Start-Menu/desktop shortcuts | **PENDING** | C-PLAT / PM-owned installer scripts |
| Android launcher (adaptive foreground) + splash | **IN FLIGHT** | open PR #97 (`feat(android): wire owner brand for launcher and splash`) |

The PR's own scoping note ("window icon/wizard/installer/Android targets belong to C-DESIGN/C-PLAT/C-AND-STORE and are untouched here") is accurate.

Filed per ANY AGENT pair-review protocol. Not audited: the PNG asset content itself (owner-provided), the locked-card state beyond the untouched-region claim.
