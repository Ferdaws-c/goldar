# Run Goldar on Windows

Goldar’s Source Desk is a local, read-only dashboard for saved Fed release metadata. It uses the Python 3.13 standard library. [`.python-version`](../.python-version) pins the Windows CI build to 3.13.7. Other Python 3.13 patch versions are supported by the launch command. There are zero third-party Python packages to install or lock.

## Open the Source Desk

From PowerShell at the root of your checkout, run the app.

```powershell
py -3.13 -m goldar
```

Open [the dashboard](http://127.0.0.1:8765/) or [the health endpoint](http://127.0.0.1:8765/health). Press **Ctrl+C** in the terminal to stop. For another port, run `py -3.13 -m goldar --port 8766`. Pass `--port 0` to let Windows select a free port and print the resulting URL.

Run the [Fed intake](#store-fed-records) to populate the local store, then choose **Refresh view** in the dashboard. The view shows the latest retained revision for each release, its original Fed link, publication and receipt times in UTC, and the source’s last successful check. The stale label starts one hour after that check. The next-intake line shows the saved request cooldown or grant status.

The [source API](http://127.0.0.1:8765/sources) reads local data only. The separate app health endpoint reports process liveness and build identity. A source archive without Git metadata reports a null revision in health JSON.

## Read the Fed feed

Run one live request from the checkout root. The default output is a metadata count and UTC receipt time.

```powershell
py -3.13 -m goldar.fed_rss
```

Append `--show-items` to inspect allowed titles, original links and timestamps locally. The collector uses the [Fed source grant](../docs/build/evidence/G02-fed-rss.md#source-grant). It records the request cooldown in `%LOCALAPPDATA%\Goldar\source-budget.sqlite3`. This file contains quota state only. Publication time comes from the publisher, and receipt time comes from the collector. Use the persistent intake below to make records available in the dashboard.

## Store Fed records

Fetch and save one Fed batch. Then inspect the local record count and last successful check without contacting the provider.

```powershell
py -3.13 -m goldar.ingest_fed
py -3.13 -m goldar.ingest_fed --status
```

On Windows the data file is `%LOCALAPPDATA%\Goldar\sources.sqlite3`. The request budget is shared with the one-shot G02 command, so both respect the 15-minute per-source cooldown. The intake reports inserted, revised, duplicate, expired and skipped counts. A successful save commits the candidate HTTP validators with the records. A failed save leaves the prior checkpoint available.

The store keeps Fed title, link, provider identity and timestamps under the [30-day metadata scope](../docs/build/evidence/G03-fed-storage.md#retention-and-identity). Status and history reads apply retention before returning results. The [storage evidence](../docs/build/evidence/G03-fed-storage.md) explains the correction, recovery and restore checks.

## Replay event classification

```powershell
py -3.13 -m goldar.events --demo
py -3.13 -m goldar.events
```

The first command prints the labeled synthetic replay without writing local data. The second classifies retained Fed metadata and saves any new event revisions to `%LOCALAPPDATA%\Goldar\events.sqlite3`. Inspect a saved event with `py -3.13 -m goldar.events --history <event_id>`. See [the G05 evidence](../docs/build/evidence/G05-event-classification.md).

## Verify

```powershell
py -3.13 -B -m unittest discover -s tests -v
```

The [Windows workflow](../.github/workflows/windows.yml) runs the same suite on a clean hosted checkout. See the [G04 card](../docs/build/modules/G04.md), the [API contract](../docs/build/CONTRACTS.md#webapi-surface), and the [browser evidence](../docs/build/evidence/G04-source-desk.md) for review. The dashboard listener is restricted to loopback.
