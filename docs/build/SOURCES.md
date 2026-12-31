# Research and source registry

Use the links to verify specific claims and contract choices. A linked API document establishes published capability. Account entitlement, permitted use and observed performance require their own evidence. This guide attaches references as links and summaries. Licensed datasets, articles and standard texts remain with their owners.

## Data and content sources

| ID | Primary reference | Goldar use and status |
|---|---|---|
| DS-01 | [Federal Reserve FOMC calendar and statements](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) | First proposed calendar/release demonstration. Link the official release and capture its revisions. Verify fields, terms, polling and archive coverage before enabling collection. |
| DS-02 | [BLS release calendar](https://www.bls.gov/schedule/news_release/) and [BLS API](https://www.bls.gov/developers/) | Scheduled inflation/employment context. Check actual release timestamp and API quota. The release agency and a licensed consensus feed serve distinct roles. |
| DS-03 | [BEA release schedule](https://www.bea.gov/news/schedule) and [BEA API](https://apps.bea.gov/api/) | GDP and PCE candidates. Track publication time and revisions separately. |
| DS-04 | [FRED/ALFRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html), [API key](https://fred.stlouisfed.org/docs/api/api_key.html) and [FRED terms](https://fred.stlouisfed.org/legal/) | Macro series and vintages. Check each series’ provenance and permissions. A vintage date provides date-level information and may need an independent source for time of day. |
| DS-05 | [Alpha Vantage gold endpoints](https://www.alphavantage.co/documentation/), [quota guidance](https://www.alphavantage.co/support/) and [terms](https://www.alphavantage.co/terms_of_service/) | Candidate XAU/USD spot and daily history. Goldar has no authenticated evidence yet. Test actual symbol, unit, side, time, cadence and retention. |
| DS-06 | [Twelve Data commodity catalog](https://twelvedata.com/exchanges/commodity), [pricing](https://twelvedata.com/pricing) and [terms](https://twelvedata.com/terms) | Candidate spot aggregate. Verify symbol-specific entitlement and delay, per-plan use and restrictions on retention in fills, backups and datasets. Marketing data ranges alone leave those questions open. |
| DS-07 | [ICE LBMA benchmark and licensing](https://www.ice.com/iba/lbma-precious-metals) and [CME gold futures](https://www.cmegroup.com/markets/metals/precious/gold.html) | Reference instrument context. Classify benchmark observations and futures separately from spot quotes. Use only under applicable rights. |
| DS-08 | [World Gold Council Goldhub](https://www.gold.org/goldhub), [Gold Return Attribution Model](https://www.gold.org/goldhub/tools/gold-return-attribution-model) and [CFTC positioning reports](https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm) | Research context for macro, ETF and positioning channels. Track frequency, as-of dates, publication lag and licensing. Treat attribution as research context, with no causal or predictive claim. |
| DS-09 | [GDELT data documentation](https://gdeltproject.org/data.html) and [GDELT 2.0 release notes](https://blog.gdeltproject.org/gdelt-2-0-our-global-world-in-realtime/) | Optional news metadata/discovery. Confirm relevant publication cadence, rights, deduplication and coverage first. Publisher text rights are separately determined. |
| DS-10 | [Telegram content terms](https://telegram.org/tos/content-licensing), [API terms](https://core.telegram.org/api/terms) and [bot developer terms](https://telegram.org/tos/bot-developers) | Channel ingestion disabled by default. Published terms restrict scraping and AI use of platform content, including public channels. Require specific permitted use before designing a live connector. Prefer the publisher’s authorized direct feed. |
| DS-11 | [Telegram Bot API](https://core.telegram.org/bots/api#sendmessage) and [bots FAQ](https://core.telegram.org/bots/faq) | Outbound notices to opted-in chats. Check approved credentials and destination, retries, actual API response and expiry in G12. A transport acknowledgement is separate from user receipt. |
| DS-12 | [Official FX via TCMB EVDS](https://evds3.tcmb.gov.tr/) | Optional TRY display or contextual data. Verify access, rate semantics, freshness and use rights. The spot USD price and FX rate have independent timestamps. |

For additional publishers, use approved APIs or RSS and only capture webpage content when applicable terms explicitly permit the intended access and use. Licensed transcripts and captions are later candidates. Track costs and rate limits. Avoid using chat forwards as proof of rights. Each collector begins with a minimal allowlist and an off switch.

### Admission record for each source

Record source/vendor and owner, public terms and checked date, access method, approved fields, allowed capture/retention/deletion/embedding/model/display/redistribution rights, credentials reference, rate-limit and retry policy, file/record limits, expected delay, tested coverage, timestamp/revision precision, redacted probe, contact and approval. Record whether the source is candidate, approved, limited, disabled or expired. When missing rights block a feature, record the blocker and an independently eligible alternative if one exists.

## Engineering and research

| ID | Reference | Applies to |
|---|---|---|
| ER-01 | [Lewis et al., Retrieval-Augmented Generation, NeurIPS 2020](https://papers.nips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) | G08–G10. RAG design vocabulary and retrieval baseline rationale. Goldar measures its own grounding and errors. |
| ER-02 | [OWASP LLM01 prompt injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) and [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | Untrusted source tests, constrained tools, recorded risk decisions and oversight. |
| ER-03 | [SQLite locking and rollback](https://www.sqlite.org/lockingv3.html), [WAL advisory](https://www.sqlite.org/wal.html#the_wal_reset_bug), [SQLite backup](https://www.sqlite.org/backup.html) and [FTS5](https://www.sqlite.org/fts5.html) | G00/G03/G08. Journal-mode and search decisions, and evidence required before proposing WAL. |
| ER-04 | [Python sqlite3](https://docs.python.org/3/library/sqlite3.html) and [Windows Task Scheduler settings](https://learn.microsoft.com/en-us/windows/win32/taskschd/taskschedulerschema-settingstype-complextype) | G01/G11/G14. Verify actual library versions and unattended behavior on the target. |
| ER-05 | [Hyndman and Athanasopoulos, time-series cross-validation](https://otexts.com/fpp3/tscv.html) and [scikit-learn calibration guide](https://scikit-learn.org/stable/modules/calibration.html) | X01/X02. Chronological benchmarks, out-of-sample scores and probability calibration. |
| ER-06 | [Türkiye Personal Data Protection Authority](https://www.kvkk.gov.tr/) | G00/G12/G14. Review data minimization, retention, notification identifiers and applicable obligations with the team before an external pilot. |
| ER-07 | [ISO/IEC/IEEE 29148:2018](https://www.iso.org/standard/72089.html), [ISO/IEC/IEEE 42010:2022](https://www.iso.org/standard/74393.html), [ISO/IEC/IEEE 29119-3:2021](https://www.iso.org/standard/79429.html) and [ISO/IEC 25010:2023](https://www.iso.org/standard/25010) | Requirements, architecture views, test documentation and quality attributes. See [final documentation plan](STANDARDS_AND_HANDOFF.md). The references establish scope and editions, and the team will check any faculty-mandated template. |

The existing team RAG code is separate prior work. Compare its interface and measured results locally before reuse, and record ownership and licence approval. Its existence does not establish Goldar integration, evaluation or rights to its corpus.
