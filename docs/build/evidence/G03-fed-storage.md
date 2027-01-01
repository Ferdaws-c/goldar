# G03 Fed metadata storage verification

**Status:** ACCEPTED by Ferdaws in the project conversation on 2027-01-01 UTC. Ferdaws accepted G02 and authorized G03 on 2027-01-01 UTC in the project conversation. Work starts from `e856fb4`. Codex implemented the storage change and ran the checks. Separate reproduction by Amer was not recorded. The owner also authorized G04.

## Run the intake

```powershell
py -3.13 -m goldar.ingest_fed
py -3.13 -m goldar.ingest_fed --status
py -3.13 -B -m unittest discover -s tests -v
```

The first command charges the existing G02 quota, reads the Fed RSS once and commits the batch. Status reads local counts and the last successful checkpoint. The database is `%LOCALAPPDATA%\Goldar\sources.sqlite3`. The [G04 Source Desk](G04-source-desk.md) reads the retained data.

## Retention and identity

The [Fed source grant](G02-fed-rss.md#source-grant) covers approved metadata for local inspection. Use a rolling 30-day window from first receipt of each revision. Filter known publication dates already outside that window on intake. Unknown publication dates remain unknown and expire by local receipt. As content expires, remaining revisions keep their order. If a record with unknown publication date is collected again after its retained history expires, it starts a new local history.

The canonical release URL within the Fed source identifies a release. The GUID and original timestamp are retained with each accepted material revision. A repeat with the same title and normalized publication time keeps the first observation, even if the feed changes the GUID. Distinct official release links remain distinct. A correction is a new immutable revision with a local availability time assigned when the transaction accepts it. Publisher time is never used as a substitute for local availability.

Intake, status and history operations remove expired rows. A database that is closed receives maintenance the next time the store is used. The store uses SQLite secure-delete for removed rows. Production backup retention and deletion from separate copies require their own operational policy. Test backups were isolated and temporary.

## Verification

| Check | Observed |
|---|---|
| Windows offline suite | PASS · 30 tests on Python 3.13.7 and SQLite 3.50.4. Exact repeats across reopen stayed one record. Corrections and a reversion had ordered revisions. Conflicting versions within one batch rolled back. |
| Checkpoint and recovery | PASS · A child exited after writing a revision inside the uncommitted transaction. After the lease expired, a new store saw the original record and cursor. A separate injected final job-write failure rolled back the already-written checkpoint and revision. |
| Contention and restore | PASS · Concurrent runs produced one active lease. A separate restored database retained source history and validators and passed `PRAGMA integrity_check`. Journal mode was `delete`. |
| Live Fed intake · 18:30:02 UTC | PASS · Feed returned 15 admissible entries. Three fit the 30-day window and persisted, and 12 were filtered as expired. The real operation took about 620 ms. A separate status process observed three records and three revisions. The stored ETag and Last-Modified were present. SQLite reported `delete` and integrity status `ok`. One stored [official release](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261230a.htm) kept its December 30 publisher timestamp and January 1 local availability. |
| Immediate repeat | PASS · A second CLI invocation returned `local_quota` without making another request. The local checkpoint and all three records survived. Repeated upstream content and 304 behavior were checked with fixtures. |
| Clean GitHub checkout | PASS · An isolated Windows clone at `b14dc00` passed all 30 tests and kept its worktree clean. |
| Hosted Windows CI | PASS · The `windows-smoke` job at `b14dc00` set up pinned Python 3.13.7 and passed the offline suite. [GitHub Actions run 53181059839](https://github.com/Ferdaws-c/goldar/actions/runs/53181059839). |

The evidence covers FR-02 / T-02, source deduplication in FR-03 / T-03, source storage in FR-05 / T-05, and the local transaction and restart portion of QR-01 / T-13. The [current handoff](../STATE.md) records the review gate.
