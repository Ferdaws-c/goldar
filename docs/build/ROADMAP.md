# Goldar roadmap for two people

The discovery gate precedes five cumulative product phases. Each phase ends with a working, repeatable demonstration of a smaller version of Goldar. The roadmap retains the intent of the original Goldar phases. Forecasting and paper simulation have separate gates.

## Discovery gate

**[G00](modules/G00.md) · Confirm the first delivery.** Ferdaws defines the user, sources and acceptance examples. Amer verifies one actual permitted source and the target Windows runtime. Together, approve the event schema, source rules, demo scope and open risk list. The evidence is a reviewed design and a disclosed manual replay script for the first demo. G00 starts from planning evidence.

## Core product phases

| Phase | Small goals in order | Working showcase |
|---|---|---|
| **1 · Source desk** | [G01](modules/G01.md) Start the Windows app and show health. [G02](modules/G02.md) Read the Fed Monetary Policy RSS feed under the metadata-only grant. [G03](modules/G03.md) Persist and deduplicate source records. [G04](modules/G04.md) Expose the source desk. | Open Goldar locally, pull the approved source, and inspect the timestamp and original link. Replay a duplicate and show a single entry. Simulate an outage and show source health. |
| **2 · Event explorer** | [G05](modules/G05.md) Group source reports and classify gold relevance. [G06](modules/G06.md) Ingest one official calendar and attach a release to its scheduled event. [G07](modules/G07.md) Add supporting market context and event timeline. | Open a Fed event with the official evidence, actual-vs-expected fields where licensed, duplicate reports grouped, and irrelevant or unverified items explained. Market context can be shown with a labeled fixture until a feed is approved. |
| **3 · Cited research assistant** | [G08](modules/G08.md) Retrieve approved, time-eligible evidence. [G09](modules/G09.md) Run bounded agent tasks. [G10](modules/G10.md) Verify claims and publish an informational brief or abstain. | Ask why a Fed announcement mattered. Open each citation. Switch to a conflicting or late record and show the system flagging uncertainty or withholding the brief. |
| **4 · Event watch and Telegram** | [G11](modules/G11.md) Run routine and elevated monitoring with quotas and recovery. [G12](modules/G12.md) Send a reviewed news alert through a durable outbox to an opted-in test chat. | Replay one release near a scheduled window, see Goldar raise monitoring, then receive one cited Telegram news alert. Replay duplicates and recover a simulated outage without sending expired alerts. |
| **5 · Evaluated Windows MVP** | [G13](modules/G13.md) Freeze a labeled dataset and benchmark alerts and RAG. [G14](modules/G14.md) Run a controlled pilot and test restore, errors and resource budgets. [G15](modules/G15.md) Package the app and assemble the SRS, architecture and test evidence. | Install on the target Windows machine and show the approved-source-to-alert flow. Present measured pilot and evaluation results, audited failure behavior and the release documentation. |

## Hybrid source plan

Use official sources for evidence, discovery APIs for leads, and entitled price feeds for market context. Keep the three roles in the same event pipeline with separate provenance. A breaking-news lead stays unverified until backed by eligible evidence. An observed price change can be compared with a release in the research phase.

| When | Source role and candidates | Gate |
|---|---|---|
| G02–G04 · Source desk | **Official RSS first.** Start with the Federal Reserve Monetary Policy RSS feed. G03 commits metadata with its source checkpoint. G04 shows provenance and freshness. | [Fed grant and evidence](evidence/G02-fed-rss.md). This is the only live G02 connector. |
| G05–G06 · Event explorer | **Official verification.** Candidate central banks are the ECB and Bank of England. For PBOC, use an accessible official publication or a permitted BIS-hosted statement where it covers the event. Candidate geopolitical authorities are IAEA, the US State Department, and UN Security Council. | Review terms and permitted fields per endpoint. Record the original speaker or publisher and any gaps in coverage. Keep blocked endpoints disabled. |
| After the first verified event path | **Discovery.** Evaluate GDELT first or compare NewsAPI and Alpha Vantage News & Sentiment. Map headline, original link, and times when permitted. Syndicated copies count as one underlying source. | Check plan, rate limits, publisher rights, and permitted retention or model use. Test incremental value on the human-labeled G05 sample. |
| G07 · Market context, X01 for history | **Price observations.** Probe Pyth XAU/USD first. Compare Alpha Vantage or Twelve Data if needed. Use WGC for research, LBMA for benchmark context, and CME for futures context. | Confirm API entitlement, instrument semantics, publish time, freshness, trading hours, and retention/display rights. For historical analysis, confirm usable point-in-time coverage and permitted history. |
| G11–G12 · Watch and delivery | **Event watch and outbound Telegram.** Apply scheduler budgets and post eligible informational alerts through the outbox. | Separate source grants for any inbound channel content. Keep the Windows app as the MVP and validate always-on hosting or a mobile app separately. |

Prefer published APIs and official feeds. Admit HTML collection only after checking the specific endpoint and permitted use. See [sources and rights](SOURCES.md).

## What each showcase must establish

- Start from a reproducible build and a known data mode. Show a persistent outcome on screen, then show a failure or degraded path.
- Use a small named dataset and an example timeline reused across phases. Label fixtures and historical replays visibly. Keep network and delivery evidence tied to the actual test environment.
- External blockers remain visible. A replay can be showcased while the corresponding live-access gate stays BLOCKED. For the final pilot, approved live evidence and independent review are separate acceptance items.
- Keep one active implementation module at a time. Within it, one person builds and the other prepares acceptance evidence and reviews the change.

## Conditional extensions

These phases require joint scope approval. Existing Goldar scope covers informational alerts. The core product can ship without these extensions.

| Phase | Small goals | Working showcase |
|---|---|---|
| **6 · Quantitative research workbench** | [X01](modules/X01.md) License and time-align quote/event history. [X02](modules/X02.md) Register walk-forward evaluation and compare simple 1- and 5-trading-day baselines with and without event features. | Replay a locked historical interval, inspect source and model versions, and compare metrics after costs. Display research-only results or no qualifying model according to the evidence. |
| **7 · Paper portfolio and qualified alerts** | [X03](modules/X03.md) Implement a simulated ledger and manual orders. [X04](modules/X04.md) Add deterministic paper risk decisions and a separate Telegram paper-signal route. | Show a reconcilable simulated fill. Replay an eligible decision and a failed case. Confirmed paper signals require an approved model and fresh, entitled quotes. A stale quote gives NO_SIGNAL even when a news alert already exists. |

No calendar promise is implied by module order. After G00, the team estimates capacity from the first end-to-end slice and records dates against the review checkpoints.
