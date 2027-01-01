# Decisions and risks

Status PROPOSED indicates a design for team review. The decisions below are not evidence of implementation or owner acceptance. Record date, approver, verification reference and replacement decision when a choice changes.

| ID | Proposal and rationale | Change trigger |
|---|---|---|
| ADR-G01 | Use a Windows-local modular monolith with a loopback UI/API and supervised workers. A small team can test one deployable project while keeping side effects behind adapters. | Measured resource or reliability need for separation. |
| ADR-G02 | SQLite for durable records and optional FTS5 for initial retrieval. Verify the actual runtime and rollback-mode behavior. Keep search indexes derived. | Production-like contention or an explicitly verified alternate database/runtime. |
| ADR-G03 | Rights-aware source registry, point-in-time versioned evidence and deny-by-default external access. Preserve exact provenance across corrections. | Binding terms or technical evidence requiring a contract revision. |
| ADR-G04 | Start with lexical retrieval and a deterministic validator. Compare any adapted MultiAgentic RAG implementation against that baseline behind read-only tools. | Better measured grounding/coverage with acceptable latency, data rights and resource cost. |
| ADR-G05 | Outbound Telegram uses a durable outbox and local opt-in. Separate source authorization from delivery configuration. | A pilot-supported notification change requiring a new adapter. |
| ADR-G06 | Reserve “paper signal” for a separately approved extension. Core uses verified informational EventAlert decisions. | Owner-approved scope revision with eligible data, validated model, paper risk policy and traceability. |
| ADR-G07 | Use 29148, 42010 and 29119-3 as references for an evidence-linked final document set. Keep working requirements and architecture current as the build proceeds. | A course, sponsor or institution specifies a different required format. |

## G01 runtime decision

**ADR-G08 · Local fixture app on Python 3.13.** G01 uses the standard-library HTTP server bound to loopback. It pins Python 3.13.7 for Windows CI and has zero external Python dependencies. This supports the first screen and health contract on the G00-tested runtime. Revisit the server before the app requires non-local deployment or write endpoints, and qualify any replacement against the same health contract. See the [Windows run guide](../../goldar/README.md) and [G01 evidence](evidence/G01-windows-setup.md).

## G02 source decision

**ADR-G09 · Hybrid intake, one granted source first.** The Fed grant allows the single official RSS endpoint and local use of release metadata. Direct HTTPS rejects redirects. SQLite persists a request-attempt cooldown before transport. Source-item and validator transactions start in G03. Future official evidence, discovery metadata, and price observations enter through distinct grants. See [the hybrid roadmap](ROADMAP.md#hybrid-source-plan) and [G02 evidence](evidence/G02-fed-rss.md).

## G03 storage decision

**ADR-G10 · Fed metadata and its checkpoint share a rollback-mode transaction.** Keep the quota database separate. Use rollback DELETE journaling, FULL synchronization, explicit schema versioning, and an exclusive logical intake lease. Content identity follows the canonical release URL scoped to the authority. Material corrections are retained as revisions. The [retention and recovery evidence](evidence/G03-fed-storage.md) covers the first-source trust boundary. Revisit journaling or migration behavior after measured contention and a verified SQLite upgrade.

## G04 read model decision

**ADR-G11 · Source health follows the last successful check.** The loopback Source Desk reads a bounded page of retained releases and the G03 checkpoint. It reports source freshness independently of app liveness, attempt failure, and quota cooldown. Use a one-hour stale threshold for the manual MVP, then revisit it when monitored schedules are measured in G11. The [G04 evidence](evidence/G04-source-desk.md) records the UI and API checks.

## G05 classification decision

**ADR-G12 · Explainable headline rules before learned classification.** Evaluate human-labeled English and Turkish examples with an explicit review fallback. Use the official Fed URL to preserve distinct releases, exact-title grouping for unanchored synthetic candidates, and reviewed event references for broader grouping. Carry forward source origins and evidence revisions. Treat labels as relevance hypotheses. The [G05 evidence](evidence/G05-event-classification.md) documents examples and known coverage limits.

## Risk register

| Risk | Impact | Action and owner |
|---|---|---|
| RS-01 Source rights, access or quota unavailable | Blocks affected live ingestion, RAG use or quote-based simulation. | Ferdaws records rights and sought approvals. Amer runs authorized redacted probes. Replay demo stays explicitly labeled. |
| RS-02 Duplicate or conflicting reports | False corroboration and repeated notifications. | Amer groups content by event and records source independence. Ferdaws reviews disputes and tolerances. |
| RS-03 Prompt injection or invented citation | Unsafe actions or misleading summaries. | Amer enforces host tool boundaries and checks schemas and citations. Ferdaws reviews adversarial fixture outcomes. |
| RS-04 Incorrect time semantics | Historical leakage or stale user decisions. | Amer stores first eligibility and revisions. Ferdaws reviews replay and chronology cases. |
| RS-05 Slow or expensive agent steps | Missed reaction windows and unstable local performance. | Amer measures stage latency, request/tokens, budget and fallback. Ferdaws approves the resulting demo targets. |
| RS-06 Restart, outbox or database failure | Lost records, duplicate alerts, misleading success status. | Amer tests leases, crash, restore and external unknown acknowledgement. Ferdaws reviews evidence. |
| RS-07 Existing RAG permissions or dependency mismatch | Reuse blocked or attribution incomplete. | Ferdaws checks contributors and redistribution. Amer defines adapter boundaries and benchmarks a simpler independent implementation. |
| RS-08 Small team and deadline pressure | Unreviewed or incomplete scope. | Both reduce sources, personas and model variants before broadening the phase. Maintain one active implementation module. |
| RS-09 External messaging/privacy or financial positioning | Higher requirements for public release and participant data. | Ferdaws records audience, purpose, opt-in and applicable review. Amer retains only necessary IDs and redacts logs. |
| RS-10 Forecast fails evaluation | No justified paper signal. | Both protect the holdout and publish the empirical outcome. The core intelligence product and independent manual simulator can still be showcased under their own gates. |

External terms and quantitative methodology are linked in the [source registry](SOURCES.md).
