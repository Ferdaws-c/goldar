# G00 discovery and feasibility record

**Status:** READY_FOR_REVIEW. Discovery probes executed on 2026-12-31 UTC. Goldar planning baseline is `81995e3`. Build guide snapshot at the time of the probes is `dad4170`. Codex prepared the evidence. Ferdaws owns scope and source admission. Amer is the proposed reviewer and can reproduce the probes on the deployment machine. Review and acceptance are pending.

## First user journey

The first user is a Windows-based gold-market follower who wants to know when the Fed issued a policy statement and open the original source. The first working showcase is the Source desk in [Phase 1](../ROADMAP.md). It lists recent official monetary-policy feed items with publisher, source link, published time, fetch time and health. Replay the same item to demonstrate deduplication. Simulate an outage to show stale state and the last successful check. The calendar is a human cross-check in Phase 1. Scheduled release matching comes in [G06](../modules/G06.md).

The RSS feed includes types of releases beyond FOMC statements. Source identity does not establish event type or relevance. Preserve the feed's source attribution and show pending or unknown fields honestly. Source intake and health are enough for the first demonstration. RAG, live market quotes, outbound notifications and paper simulation belong to later modules or extensions.

## Candidate source admission

| Field | Proposed DS-01 configuration |
|---|---|
| Authority and endpoint | Federal Reserve Board. [Monetary Policy RSS catalog](https://www.federalreserve.gov/feeds/feeds.htm) and [feed endpoint](https://www.federalreserve.gov/feeds/press_monetary.xml). Single HTTPS endpoint, no credentials, no redirects for the first collector. |
| Official corroboration | [FOMC calendar](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) for meeting dates and statement links. Calendar access in G00 is a one-off check. Future automated collection requires its own approved scope. |
| Rights and fields | Reviewed the Board's [disclaimer](https://www.federalreserve.gov/disclaimer.htm) on 2026-12-31 UTC. The Board describes its own site information as public domain unless indicated otherwise and asks for attribution. Propose taking only title, canonical link, GUID, publisher date, source ID and local receipt time. Verify each link against the approved host and exclude third-party items and restricted material. |
| Intended use | Local display and retention of approved metadata only. No raw descriptions, publisher bodies, embedding, model ingestion or outbound redistribution in the initial grant. Propose 30 days of local metadata retention, subject to team approval. |
| Quota and size | Initial project budget of one fetch per 15 minutes and at most four attempts per rolling hour, including manual and failed attempts. One in flight, 15-second timeout and 512 KiB response ceiling. No provider quota was published in the materials reviewed. These are proposed project limits. Record 304 as a successful check without adding a new item. Respect backoff and `Retry-After` where present. |
| Parsing and provenance | Use a streaming limit and an XML parser with DTD and external fetching disabled. Handle BOM and declared encoding. Persist the raw `pubDate` and its UTC parse separately from local `received_at` and eligibility. Missing or invalid dates remain unknown. |
| Condition before enablement | **Candidate.** Ferdaws signs and dates the minimum grant. Amer reviews source access, identity and expiry rules and reproduces the check. Keep the collector disabled until that approval. A new host, field or use needs a grant update. |

## Observed source evidence

Used PowerShell `Invoke-WebRequest` with the Goldar discovery user agent, 15-second timeout, no redirects and bounded investigation. No provider response body was written to the checkout or added to Git.

| Probe | Observed result |
|---|---|
| Official calendar and RSS transport · 13:33 UTC | Calendar HTTP 200, HTML, 167,464 bytes. The meeting-calendar marker and official statement links were present. Monetary Policy RSS HTTP 200, XML, 9,695 bytes and 15 item markers. The host's `robots.txt` returned HTTP 404. That result does not establish project intake rights. |
| RSS structure · 13:34 UTC | Initial parse of the decoded string failed at character one. Parsing succeeded after removing the leading Unicode BOM and prohibiting DTD processing. XML contained 15 item elements. For the sampled statement, `title`, `link`, `guid`, `category`, `description` and `pubDate` were present. ETag and Last-Modified were present. Conditional 304 behavior and feed delay were not tested. |
| Official event example | The [9 December FOMC statement](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm) had RSS `pubDate` on December 9 at 19:00 UTC. This record was first checked for Goldar on December 31. The publisher timestamp alone does not verify when the RSS item first became available. |

To reproduce, use the [RSS endpoint](https://www.federalreserve.gov/feeds/press_monetary.xml) with `Invoke-WebRequest -MaximumRedirection 0 -TimeoutSec 15`. Check status and content type, parse the XML in memory with DTD prohibited, and record the item count, GUID and publishing timestamp structure without logging bodies. Item counts, titles and timestamps can change. Capture the UTC fetch time independently.

## Windows and storage evidence

| Check | Observed result |
|---|---|
| Environment · 13:32 UTC | Windows 10 build 19045, AMD64, Python 3.13.7 with SQLite 3.50.4. Checkout volume had 51.6 GiB free at probe time. |
| Temporary SQLite smoke | Opened a disk database with Python's `sqlite3.connect(..., autocommit=False, timeout=2)`. The journal mode was `delete`. A committed row persisted, a second transaction rolled back, an FTS5 query matched one row and an online backup contained only the committed row. Backup `PRAGMA quick_check` returned `ok`. The sequence took 40.4 ms once on the local host. |
| Time-zone smoke · 13:34 UTC | Python `zoneinfo.ZoneInfo('America/New_York')` resolved 14:00 local to UTC−05:00 in January and UTC−04:00 in July. Windows `TimeZoneInfo` independently converted those inputs to 19:00 and 18:00 UTC. |
| Candidate runtime | Use the locally verified Python 3.13 line and rollback journaling initially. The installed SQLite version predates the 3.50.7 backport listed in the [SQLite WAL advisory](https://www.sqlite.org/wal.html#the_wal_reset_bug). Check the loaded SQLite version and applicable fix before proposing WAL. Test the final data location and restart recovery in subsequent modules. |

For reproduction, use a temporary on-disk database and run `PRAGMA journal_mode`, insert and commit one row, insert and roll back a second row, create and query an FTS5 table, then call `Connection.backup()` and check the destination with `PRAGMA quick_check`. The temporary probe was cleaned up. This run supports feasibility on the current host. It does not qualify production load, scheduling recovery, sustained usage, multi-user operation or another Windows machine.

## Demo script and early budgets

1. Open the [live Fed calendar](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) and match a reported statement to the authoritative link. Record when the feed was inspected, distinct from its publication timestamp.
2. Open the [synthetic Fed replay](../examples/fed-replay.json) and point out its `synthetic_fixture` mode. The USD policy range comparison gives −25 bps on each bound. A repeated article adds zero logical alerts. The later correction is ineligible at the earlier cutoff.
3. Use the replay as the Phase 1 acceptance input for repeat and unavailable-source views. Proposed local demo budget is 200 retained metadata rows, 25 rows per initial page and no model/API spend. Record fetch duration and bytes, parse failures, stale state, database size, and page load during the first actual app run. Formal latency targets follow the baseline.

## G00 checkpoint

| Requirement | Evidence and open work |
|---|---|
| FR-01 · T-01 | Public source and real parsing observed. Collector, allowed/denied configuration, repeated collection and admission review are pending G02. |
| FR-09 · T-09 | Calendars and standard/daylight time handling sampled. Scheduler, monitoring tiers and cooldown are pending G06 and G11. No precise release time is inferred from a date-only calendar entry. |
| QR-02 · T-14 | Minimal source grant proposed. No authentication or provider content persisted in discovery. Runtime enforcement, retention, private data and permission tests belong to the relevant later modules. |

Decision for review: approve the one-source Windows showcase, metadata-only access and proposed limits. Amer independently reproduces the scope-critical source and Windows tests. Ferdaws then records acceptance or specific findings in the [current handoff](../STATE.md). G01 requires a separate authorization.
