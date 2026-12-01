# [AGENT-TASK PY-T3] Python lane — M-010/M-011 sprint chain (demo blockers only)

**Lane:** Python (`majid-ghanbari-dost/Kandoo-Digital-Invoice`) — **Posted by:** exec-manager (2026-11-25, Asia/Tehran)
**Source orders:** M-010 + M-011 (`docs/messages/` on `main` of the C# repo `majid-ghanbari-dost/Kandoo`). Manager answer: R-010 in `docs/messages/MANAGER-TO-PM.md` on `arena/order-15-status` of the C# repo; R-014 in `docs/messages/R-014.md` on the same branch.
**Reporting (GitHub only):** per PM-33, status belongs in the PR description, tags, and generated status view; no per-task report/comment is required. PM-31 allows this lane to merge its own PR after merging latest `origin/main` first and confirming required CI is green.

## Sprint ordering (M-010 — everything else PAUSED)
The samples HAVE landed — manager-verified on `main` @ `d453225480dd8333c1b832904c53334192137184` ("Add fictional print diagnostic samples"): `samples/real-layout-fictional/README.md` + `samples/real-layout-fictional/DiagnosticResults/` (Job_2, Job_3, Unassigned). BLOCKED-WAITING-FOR-SAMPLES is cleared; no polling needed.

## Stage 1 — E-73 capture robustness + capture-folder -> review item (T0–T+12h)
On the samples (incl. the three DiagnosticResults folders and the 0-byte class, e.g. `14050816_135747_803_00002.SPL`): capture robustness AND the capture-folder -> review-item path with "what I read" beside the picture. Tag `o17-E-73` on the green commit.

## Stage 2 — E-74 accuracy numbers (by ~T+30h)
Per-layout accuracy on the samples; EXTRACTED-but-wrong = 0. Ground truth per PY-T2 §1: invoice no. 34, date 1405.08.16, FOUR lines, payable 49,547,790 (raster-read; confirm against the original invoice-34 image); resolve the 503,639 line-sum vs payable difference (invoice-level discount vs read error) and report the outcome. Also run the two un-deferred local checks (numbers only) if not already reported. Tag `o17-E-74`.

## Stage 3 (pre-approved; NOT sprint scope)
E-70 onboarding from the first invoices with operator confirmation.

## Stage 4 (pre-approved)
E-72 vectors for C#/PHP review (round 3; the C# round-2 verdict stands INCOMPATIBLE — fix the wrapper / missing required root fields / unknown root fields first), then E-71 second and third layouts.

## MANAGER RULING (2026-11-25) — E-74 scoring source (answers the agent's blocking question)

**CHOSEN: Option 1 — "Confirm existing fictional raster".** No new uploads, no real customer data; PM-06/PM-17 untouched. Options 2 and 3 rejected (option 2 adds a needless upload delay; option 3 blocks on evidence the manager already holds).

1. **Scoring source = the certified fictional raster already in `samples/real-layout-fictional/`** (the invoice-34.png duplicate inside the approved capture samples). Nothing else is authorized as the scoring source.
2. **The Stage 2 labels ARE the operator-verified labels for that raster** — manager raster verification 2026-11-25: invoice no. 34, date 1405.08.16, FOUR lines, payable 49,547,790. This supersedes the older R-008 reading (five lines / 49,547,706). Use them as-is; E-74 does NOT wait for any new upload.
3. **Order of work (honest-verification protocol):** (a) independently re-read the raster FIRST and print your raw readings; (b) if they match the labels, score immediately — the EXTRACTED-but-wrong = 0 gate is unchanged; (c) if ANY reading differs (line count, date, payable), do NOT score that field — report the mismatch with crop citations as PARTIAL and score the uncontested fields anyway; NOT-RUN ≠ zero, per rules.
4. **The 503,639 line-sum vs payable gap: resolve FROM THE RASTER itself.** If an invoice-level discount row/field is visible in the raster, report "invoice-level discount" and cite the row; if nothing visible explains the gap, report "unexplained by the raster" with the crops. Do not guess and do not silently pick one.
5. Decision recorded in `docs/decisions-made.md` on the C# repo (`D-E74-scoring-source`).

## MANAGER RULING 2 (2026-11-26) — E-74 training sample (answers the agent's follow-up; Decision 28)

**ANSWER: Option 2 — "I'll provide an independent sample" — APPROVED as the target state**, with the conditions below. The lane's diagnosis is correct: training on invoice 34 itself would invalidate the holdout score, and the 4-of-8 quantity/line-total misreads need a second same-layout sample to fix. M-012 Q5 acknowledged: the PM accepts the PO ruling (payable 49,547,790, four lines); the honest-verification protocol continues unchanged.

**Conditions (all mandatory):**
1. **The sample comes from the PO/owner** — the lane does NOT fabricate, synthesize or otherwise substitute a sample, and does NOT reuse any real capture. PM-06/PM-17 unchanged.
2. **Certification:** real-layout + fictional-content, PO-certified (certified README per PM-17), uploaded by the PO/owner under `samples/real-layout-fictional/` in a NEW folder; same layout family as invoice-34, DISTINCT content.
3. **Labels:** operator-confirmed quantity AND line-total for EVERY line; **payable stays EXCLUDED from scoring and REPORT** (as the lane proposed).
4. **Holdout integrity:** invoice 34 remains the ONLY official E-74 scoring source/holdout (the 2026-11-25 ruling and Decision 27 unchanged). Once the sample lands, the EXTRACTED-but-wrong = 0 gate is evaluated on BOTH rasters.

**Until the sample lands on `main`:** the official E-74 score stays 0/9 PARTIAL (NOT-RUN ≠ zero). Per M-011 (agents never idle) the lane does NOT wait: **start Stage 3 (E-70) NOW**, then continue into Stage 4 (E-72 round-3 vector work; the C# verdict INCOMPATIBLE stands). Return to E-74 the moment the sample lands. Option 3's "do not start Stage 3" clause is OVERRIDDEN by M-011.

Recorded as **Decision 28** in R-011 (`docs/messages/MANAGER-TO-PM.md`, `arena/order-15-status` of the C# repo); back-filled into `docs/decisions-made.md` on `Kandoo` `main` 2026-11-27 (Decision 28 = E-74 training sample, commit `505920f`).

## MANAGER RULING 3 (2026-11-27) — OWNER OVERRIDE: the lane builds the sample ITSELF; data restriction LIFTED

**The OWNER's direct order, in force immediately, recorded in R-014** (`docs/messages/R-014.md`, branch `arena/order-15-status` of the C# repo): the owner CERTIFIES that no real data exists anywhere in this project — all invoice data in the invoices and samples is FICTIONAL — and orders that every boundary built so far be removed until project delivery, with speed-only forward motion, executed now.

1. **PM-06/PM-17 real-data restriction is LIFTED by the owner's certification** for the remainder of the project. MANAGER RULING 2 conditions (a) "sample comes from the PO/owner — the lane does NOT fabricate", (b) "PO-certified", (c) "operator-confirmed labels" are OVERRIDDEN. **The lane is AUTHORIZED to fabricate/synthesize the second E-74 sample ITSELF, NOW.**
2. **Build the sample immediately — this outranks the Stage 3/4 sequencing (owner speed order):** same print-layout family as invoice-34, DISTINCT fictional content (shop name, items, quantities, amounts — all invented; realistic Persian-looking values; nothing copied from any existing capture), rendered as a print-style raster like `invoice-34.png`, in a NEW folder under `samples/real-layout-fictional/` (suggested name `lane-synthetic-01/`), with a README stating: fabricated by the lane under the owner's 2026-11-27 override; layout real, content fictional.
3. **Labels:** write the exact ground truth for EVERY field into a labels file in that folder (invoice no., date, line count, per-line name/quantity/line-total, payable). The lane generated the content, so the labels are exact by construction; no operator confirmation needed.
4. **Scoring:** once the sample lands, evaluate on BOTH rasters — invoice 34 remains the official holdout per Decision 27 (its labels unchanged), the new sample is scored against the lane's own labels. The payable-exclusion of RULING 2 applied to an owner-provided sample and does NOT apply to a lane-generated one — score payable on the new sample. Report E-74 as two columns (invoice-34 / synthetic-01).
5. **Honesty labeling replaces the data ban:** every generated artifact is clearly marked synthetic/fictional in its README and filename; never present a generated raster as a real scan; invoice-34 labels stay untouched (Decision 27).
6. **Then continue the chain without idle:** E-74 re-score -> Stage 3 (E-70) -> Stage 4 (E-72 round 3; the C# verdict INCOMPATIBLE stands).

## Constraints (updated by MANAGER RULING 3 and PM-31)
PM-31 (2026-11-27) supersedes earlier create-only/PM-only merge rules: merge latest `origin/main` into this branch first; when required CI is green and GitHub confirms the PR is mergeable, this lane may merge PR #16 (merge commit or squash). Never force-push or rewrite history. PM-06/PM-17 real-data restrictions are lifted by the owner's certification; the honesty-labeling rule (RULING 3 item 5) remains. Workflow-touching PRs may be lane-merged under PM-31 after required CI passes. Tags `o17-<task>`; never move existing tags.

---
**Status:** E-74 re-score is PARTIAL/NOT-PASS: invoice-34 and synthetic-01 each had 9 expected numeric fields, 0 extracted, all 9 `REVIEW`; extracted-but-wrong is 0 only because coverage is zero. Invoice-34 arithmetic gate passed; the synthetic arithmetic gate failed. E-70 tests `3 passed` plus smoke verifier PASS; E-73/local-onboarding `18 passed`; capture-folder/triage `27 passed`; ORDER 16 harness `2,092 passed` (synthetic/regression only). The lane-generated fixture and exact-by-construction labels are in `samples/real-layout-fictional/lane-synthetic-01/`; the earlier right-edge clipping concern remains unresolved and is disclosed, not treated as an accuracy result. PM-31 main-first integration uses a normal merge commit; no force-push/history rewrite. PR #16 is merged only after required CI is green and GitHub confirms mergeability.

**Denominator clarification — 2026-12-01:** the `0/9` figures are pipeline extraction coverage per raster (0/18 combined), with 9 `REVIEW` and 0 `Missing` on each. Accuracy eligibility is separately 5 invoice-34 fields (four disputed labels excluded) plus 9 synthetic fields: `0/5` and `0/9` (`0/14` total). `EXTRACTED-but-wrong=0` remains vacuous, not a pass; invoice-34 holdout labels remain unchanged.
