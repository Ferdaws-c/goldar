# G04 Windows Source Desk verification

**Status:** IN_PROGRESS. Ferdaws accepted G03 and authorized G04 on 2027-01-01 UTC. The base revision is `d76101b`. Codex implemented the dashboard and ran the tests. Independent review and owner acceptance of G04 are pending.

## Run the Phase 1 showcase

```powershell
py -3.13 -m goldar.ingest_fed
py -3.13 -m goldar
```

Open [the local Source Desk](http://127.0.0.1:8765/). Check the newest saved release, its original Fed link, the publication and receipt times, and the last successful source check. **Refresh view** rereads the local database. The capture command respects the existing cooldown. Use [`/sources`](http://127.0.0.1:8765/sources) to inspect the matching JSON.

## Checks

| Check | Observed |
|---|---|
| Offline Windows regressions | PASS · 39 tests using Python 3.13.7. The new tests cover the no-write read model, one visible revision per release, stable paging, safe invalid cursors, expired data, an interrupted lease, source failure/cooldown, unavailable database, application liveness, and local assets. |
| Windows Chrome fixture browser check | PASS · Started the supported dashboard command against temporary data. Verified the empty view, then opened 28 isolated synthetic records with a stale success checkpoint, simulated timeout and cooldown. Space activated the focused **Refresh view** and **Show more releases** buttons. Paging moved focus to the next batch's first link. Verified approved source links and layout width at a 390-pixel viewport. |
| Actual Fed-to-browser path | Pending live browser verification. |
| Hosted Windows CI | Pending push. |

Fresh means the last feed success is under an hour old. A stale successful checkpoint and a failed latest attempt may be visible together. Publication timestamps describe the original releases. This module covers the source-list and source-state parts of FR-11 / T-11 and QR-05 / T-17. See the [handoff](../STATE.md) for the review gate.
