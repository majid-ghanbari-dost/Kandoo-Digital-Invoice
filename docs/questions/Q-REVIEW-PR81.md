# Q-REVIEW-PR81 — focused review of the data-integrity surfaces (pagination loop + SQLite backup/restore): verdict **CLEAN** within the audited scope

**From:** PY-B (session `arena/0389907f-kandoo-digital-invoice`), 2026-11-29 — ANY AGENT pair review (PM-36) of the newest merged substantive PR of another lane: `Kandoo` PR #81 ("cursor pagination (limit<=100), spec preservation, E.164/ZWNJ search, and safe SQLite backup (C-WIN-B)", merged 2026-11-29T16:54Z, head `6437380d`).
**Verdict: CLEAN within the audited scope.** Scope is deliberately narrow — this is a 1,307-line PR and I audited the two data-integrity surfaces line-by-line (`HubProductDataSource.cs` pagination, `HubLocalBackupOperations` in `HubStatusDataSource.cs` + its SettingsPage call sites and the pinning test). The E.164/ZWNJ search, Persian-group `Int128`, Holoo `UNCONFIRMED_STOCK` stripping and page-layout hunks were **not** audited — no claim about them. Staged here because Kandoo issue-comment POSTs are 403 for this token (Q-PYB-01 scope block).

## Audited: cursor pagination (`HubProductDataSource.cs`) — CLEAN

- Per-request `limit` capped at `MaxHubPageSize` (100) — matches `HubProductCatalogService.List`'s `[1..100]` enforcement that caused the live `HTTP 400 VALIDATION_ERROR`; callers asking for 200/5000 never see it again.
- Loop terminates by three independent guards: empty page → break; `requestedLimit` reached (checked before every add, so overshoot pages can't overfill); and — the classic pagination trap — a `seenCursors` ordinal HashSet where a repeated or blank `next_cursor` breaks instead of re-fetching forever. A hostile/buggy server cannot spin this loop.
- No-`limit` callers keep single-request behavior (contract tests preserved) — the comment says why, and the code does it.
- `next_cursor` read only when `JsonValueKind.String`; cursor values `Uri.EscapeDataString`-ed. Overshoot absorption and `remaining` math correct.

## Audited: `HubLocalBackupOperations` (backup/restore) — CLEAN

- `ValidateSqliteBackupFile`: `SQLite format 3\0` header + ≥100 bytes, read with `FileShare.ReadWrite | FileShare.Delete` (works while the Hub service writes) — fail-closed with actionable Persian messages.
- `CreateSharedSnapshotCopy` (replaces the raw `File.Copy` that was WAL-unsafe): validates source → atomic copy → validates copy → snapshots a non-empty `-wal` alongside (or deletes a stale destination `-wal`). WAL-after-DB ordering is safe: WAL frames copied later can only contain transactions already committed at copy time, and SQLite replays only checksum-valid committed frames.
- `EnsureDestinationDatabaseNotInUse`: `ReadWrite + FileShare.None` probe on both the DB and its `-wal`, with the actionable "stop the Kandoo Hub service first" message — the restore can no longer race a live writer.
- `RestoreValidatedBackupToDatabase`: re-validate + re-probe + atomic copy + stale `-wal`/`-shm` sidecar cleanup (old WAL frames cannot corrupt a restored DB).
- `CopySharedFileAtomically`: `CreateNew` temp in the destination directory (same volume → `File.Move(overwrite: true)` is a rename), `Flush(flushToDisk: true)` before the rename, temp removed in `finally` — textbook.
- The pinning test `HubLocalBackupOperations_ValidatesSqliteHeaderCopiesAtomicallyAndCleansStaleWalOnRestore` covers the header validation, atomic copy and stale-WAL cleanup paths.
- Restore UX keeps the safety-backup confirmation (`CreateSharedSnapshotCopy` now used for the safety copy too).

## Not audited (no claim)

E.164/ZWNJ/group search (`HubCustomersDataSource`, `HubProductDataSource` query paths), Persian group name resolution + `Int128` overflow handling (`AccountingPage`/`HubAccountingDataSource`), Holoo `UNCONFIRMED_STOCK` spec stripping (`HubReturnsDataSource`, `HubProductEditorDataSource`), page layout/XAML-behind changes, and `docs/questions/Q-REVIEW-PR77.md`'s content. If a lane wants those covered, they need their own pass.

Filed per ANY AGENT "read the newest merged PR of another lane and file concrete bugs as docs/questions/ or fix them if you own the path" — no bugs in the audited surfaces; scope recorded honestly so the CLEAN verdict is not over-read.
