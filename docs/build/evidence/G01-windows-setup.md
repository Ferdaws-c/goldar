# G01 Windows app setup evidence

**Status:** ACCEPTED by Ferdaws in the project conversation on 2027-01-01 UTC. The owner accepted G00 and authorized G01 in the project conversation on 2026-12-31 UTC. G01 covers the loopback fixture app and initial QR-04 and QR-05 checks. Base revision is `603425d488794d4d6dfed372167ab0c50e6a0879`. Codex implemented and ran the local checks. Separate reproduction by Amer has not been recorded. The owner also authorized G02.

## Reproduce

From the checkout root in PowerShell, launch the app.

```powershell
py -3.13 -B -m goldar
```

Open [the dashboard](http://127.0.0.1:8765/) and [health JSON](http://127.0.0.1:8765/health). Use `--port 0` for a free listener and read the assigned URL from the terminal. Press Ctrl+C to stop. Run the full suite with `py -3.13 -B -m unittest discover -s tests -v`.

## Local Windows checks

| Check | Expected | Observed |
|---|---|---|
| Test suite | Dashboard and health shapes, UTC, Git revision, HEAD, safe errors, loopback, invalid port and occupied port all behave as documented. | PASS · 8 tests on Windows 10 build 19045 AMD64 using Python 3.13.7. First run took 1.478 seconds. |
| Actual launch and Chrome dashboard · 14:09 UTC | CLI announces URL. Browser displays Fixture mode, Running status, Git revision, and health link. | PASS · Started through the Python launcher on an assigned loopback port. Headless Chrome at 390 px width loaded the expected page and fields. `GET /health` returned HTTP 200, JSON, and UTC timestamps. This first check reported base HEAD while working-tree changes were under test. |
| Windows console stop | Ctrl+C reports clean shutdown and closes the listener. | PASS · An isolated Windows console probe sent CTRL_C_EVENT to the app. Goldar printed its stop message, exited with code 0 and refused a subsequent connection on the assigned port. |
| Dependency setup | Clean launch needs Python and checked-in files. | Python 3.13.7 is pinned for hosted checks. The app uses zero third-party Python packages. |

## Clean checkout and hosted CI

| Check | Observed |
|---|---|
| Clean local clone · `fc8a181` | PASS · All eight tests ran from a fresh Windows checkout with spaces in its path. The process had no Administrator token. No Python packages were installed. The checkout remained clean. |
| Fresh clone from GitHub · `fc8a181` | PASS · The app launched from the published branch. Chrome loaded the Fixture mode dashboard, and `/health` reported the published revision. Ctrl+C exited with code 0 and closed the listener. The checkout remained clean. |
| GitHub-hosted Windows CI · `fc8a181` | PASS · The `windows-smoke` job checked out the repository, installed the pinned Python, reported its version, and completed the test step successfully. [GitHub Actions run 52979460471](https://github.com/Ferdaws-c/goldar/actions/runs/52979460471). |

## Review

The first-source collector and its live permissions are in [G02](../modules/G02.md). This module is a local fixture screen with no external calls. To review G01, reproduce startup, the browser health screen, and one invalid-port or shutdown check, then record the outcome in the [handoff](../STATE.md).
