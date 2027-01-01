# G02 Fed RSS verification

**Status:** ACCEPTED by Ferdaws in the project conversation on 2027-01-01 UTC. Ferdaws accepted G01 and authorized G02 with the Fed RSS feed in the project conversation on 2027-01-01 UTC. Codex implemented and ran the checks. Separate reproduction by Amer was not recorded. The owner also authorized G03.

## Source grant

| Field | Approved scope |
|---|---|
| ID and authority | DS-01-G02-2027-01-01. Federal Reserve Board. [Published RSS directory](https://www.federalreserve.gov/feeds/feeds.htm), [exact feed](https://www.federalreserve.gov/feeds/press_monetary.xml), [Board disclaimer](https://www.federalreserve.gov/disclaimer.htm). |
| Approval and review | Ferdaws authorized this collector on 2027-01-01 UTC. Review by 2027-04-01 UTC. The live path refuses attempts on or after the review date until the grant is renewed. |
| Transport | The single HTTPS Monetary Policy RSS endpoint, standard certificate verification, no credentials, redirects refused, 15-second socket timeout, 512 KiB streaming body limit, and a body-read time budget checked between chunks. |
| Fields | Title, canonical Fed monetary press-release link, provider GUID, raw publication date, normalized publication time, and local receipt time, with authority and grant provenance. |
| Use and retention | Local inspection of approved metadata. G02 retains quota state only. G03 applies the [30-day metadata window](G03-fed-storage.md#retention-and-identity). Raw content, model use, embeddings, redistribution, and additional endpoints need separate permission. |
| Budget | At least 15 minutes between charged attempts per local shared state file. At most four attempts per rolling hour at that spacing. HTTP 429 and 503 may extend the cooldown. |

## Verification

- **Live provider check · PASS.** On Windows with Python 3.13.7 at 18:02:13 UTC, the actual CLI returned 15 admissible records, zero skips, and a measured elapsed time of 393 ms for that run. One [sample release](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261230a.htm) published at 2026-12-30 19:00 UTC carried the source grant reference. An immediate repeat from a new process returned `local_quota` before network I/O.
- **Offline regression · PASS.** `py -3.13 -B -m unittest discover -s tests -v` passed 19 tests after correcting a missing validator import uncovered on the first run. G02 tests cover field and provenance restrictions, refused redirects, denied and expired grants, malformed XML and DTD refusal, streamed size limits, conditional 304, retryable timeouts, concurrent quota enforcement, and simulated 429 backoff. The live provider check observed neither a 304 nor a 429.
- **Clean Windows checkout · PASS.** A fresh clone of the GitHub branch at `4c4bf2a` ran all 19 tests and remained clean.
- **Hosted Windows CI · PASS.** The `windows-smoke` job on `windows-2025` ran the pinned Python 3.13.7 setup and the offline regression suite successfully on `4c4bf2a`. [GitHub Actions run 53177623103](https://github.com/Ferdaws-c/goldar/actions/runs/53177623103).
- **Reproduction.** Use the [run guide](../../../goldar/README.md#read-the-fed-feed) on Windows. The manual CLI returns the count by default. Request titles and links explicitly for local review. No raw provider response was stored.

This evidence covers FR-01 / T-01 and the source intake checks for QR-02 / T-14. G03 owns durable item checkpoints and the replay timeline. See [current handoff](../STATE.md) for the review gate.
