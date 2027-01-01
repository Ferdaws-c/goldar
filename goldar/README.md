# Run Goldar on Windows

The G01 app is a local, read-only fixture dashboard. It uses the Python 3.13 standard library. [`.python-version`](../.python-version) pins the Windows CI build to 3.13.7. Other Python 3.13 patch versions are supported by the launch command. There are zero third-party Python packages to install or lock.

## Start

From PowerShell at the root of your checkout, run the app.

```powershell
py -3.13 -m goldar
```

Open [the dashboard](http://127.0.0.1:8765/) or [the health endpoint](http://127.0.0.1:8765/health). Press **Ctrl+C** in the terminal to stop. For another port, run `py -3.13 -m goldar --port 8766`. Pass `--port 0` to let Windows select a free port and print the resulting URL.

The dashboard shows the app version, Git checkout revision, startup time, and Fixture mode. A source archive without Git metadata shows **Unavailable** for the revision. The health endpoint returns `null` in that case. Health reports the running process only. Fixture mode uses no credentials or external data.

## Read the Fed feed

Run one live request from the checkout root. The default output is a metadata count and UTC receipt time.

```powershell
py -3.13 -m goldar.fed_rss
```

Append `--show-items` to inspect allowed titles, original links and timestamps locally. The collector uses the [Fed source grant](../docs/build/evidence/G02-fed-rss.md#source-grant). It records the request cooldown in `%LOCALAPPDATA%\Goldar\source-budget.sqlite3`. This file contains quota state only. Publication time comes from the publisher, and receipt time comes from the collector. The browser dashboard remains in fixture mode.

## Verify

```powershell
py -3.13 -B -m unittest discover -s tests -v
```

The [Windows workflow](../.github/workflows/windows.yml) runs the same suite on a clean hosted checkout. Review the [G01 card](../docs/build/modules/G01.md) and the [health contract](../docs/build/CONTRACTS.md#webapi-surface) before extending routes. The listener is restricted to loopback. Use the standard-library server for local fixture development.
