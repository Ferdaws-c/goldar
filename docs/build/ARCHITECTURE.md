# Goldar system architecture

**Status:** Proposed build view. Stakeholders are the market reader, source owners, the two maintainers and an independent reviewer. Their concerns are evidence, legibility, licensed use, reliable recovery, cost and reproducibility. The diagrams show logical boundaries and a candidate Windows deployment. See [research references](SOURCES.md#engineering-and-research).

## Context and component view

```mermaid
flowchart LR
    S["Approved feeds, calendars and market sources"]
    U["Reader and operator"]
    T["Telegram Bot API"]
    subgraph W["Windows host"]
        C["Source policy and collectors"]
        I["Normalize and persist"]
        E["Event cluster, calendar and context"]
        R["Read-only retrieval"]
        A["Bounded specialist agents"]
        V["Evidence gate and alert policy"]
        J["Durable jobs and monitoring"]
        O["Notification outbox"]
        D["Local API and dashboard"]
        DB[("SQLite records and search index")]
        C --> I --> E --> R --> A --> V
        I --> DB
        E --> DB
        DB --> R
        V --> DB
        V --> O
        V -->|"Typed priority hint"| J
        E -->|"Calendar state"| J
        J --> C
        DB --> D
    end
    S --> C
    U <-->|"Local browser"| D
    O -->|"Approved message"| T
    T --> U
```

| Boundary | Owns | Consumes and emits |
|---|---|---|
| Source policy and input | Capability/terms check, host allowlist, quota and provider adapters | Allowed source configuration → content or observations |
| Normalization and persistence | Time conversion, identity, revisions, source checkpoint, durable write | Provider payload → content items, normalized observations |
| Event intelligence | Calendar linkage, duplicates, relevance and lifecycle | Content and observations → versioned event |
| Retrieval and agents | Read-only evidence selection and bounded structured interpretation | Event and cutoff → evidence bundle and analysis |
| Evidence and alert policy | Citation and time checks, event priority, abstention, material corrections | Validated finding → decision and optional EventAlert |
| Scheduler | Clocks, leases, quotas, restart and cooldown | Calendar/lifecycle input → eligible collection jobs |
| UI and API | Local read views, subscriptions, authorized feedback | Stored decisions and evidence → dashboard |
| Notification | Durable delivery outbox, user opt-in, retries and expiry | EventAlert → Telegram result and audit receipt |

The proposed MVP is one versioned codebase with a localhost API and a supervised background worker on Windows. A web frontend can start as a small server-served screen. Use a Python runtime and SQLite build verified on the target. First establish a deterministic text search baseline, with SQLite FTS5 if available. A model adapter or vector index becomes necessary only if the benchmark supports it. A dedicated broker, hosted vector store and autonomous agent network are deferred.

## MultiAgentic RAG design

```mermaid
flowchart LR
    E["Versioned news event and decision cutoff"] --> R["Retrieve eligible evidence"]
    R --> C["Relevance and claim extraction"]
    R --> Q["Corroboration and source independence"]
    R --> M["Market context and alternatives"]
    C --> V["Host validates schema, evidence and time"]
    Q --> V
    M --> V
    V --> P["Policy assigns review, brief or news alert"]
```

The relevance task proposes the direct, indirect, unrelated or review label. The corroboration task distinguishes original evidence from syndicated copies and flags disagreements. The market-context task offers a cited explanation and plausible alternatives. One model can run multiple roles with separate inputs. Start with a basic search and a single analysis pass, then measure whether the added roles reduce citation and classification errors enough to justify cost and latency. Reuse the team's existing RAG adapter only after its ownership, model and data boundaries are cleared and demonstrated. The host owns validation and publication.

## Deployment and data ownership

- **Local API and UI** bind to loopback by default. The API owns settings and user actions. The UI accesses data through the API.
- **Worker** owns outbound source fetches and jobs. A narrowly scoped notification worker reads the durable outbox and sends to a permitted destination. The UI can close independently. Windows must be awake and connectivity available for collection.
- **Data directory** holds SQLite records, policy and audit state. Store only input artifacts allowed by source terms. Keep backups, generated indexes and private artifacts outside Git. Treat the index as rebuildable from eligible source versions. Verify rollback journaling and backup behavior with the real project workload. Evaluate WAL only after verifying the loaded SQLite library includes the relevant fix.
- **Trust boundaries** separate provider content, the host, any model endpoint, and Telegram. Model calls receive approved excerpts and a narrow allowlist of read-only functions. Secrets and channel identifiers remain outside prompts. The host controls HTTPS destinations, payload size, timeouts, quotas and outbound delivery.

## Source and decision boundaries

A scheduled Fed release changes monitoring frequency. It becomes evidence only after receipt and verification. An alert may state that a release occurred and explain what is known. A conflicting or late report can create a correction entry or an abstention without rewriting history. An alert consumes a vetted event revision, never free-form agent prose. A Telegram response records API acceptance or error, distinct from the recipient reading the message.

Optional forecasting and paper simulation run behind separate interfaces. A research model consumes a fixed as-of snapshot and emits a versioned forecast. A deterministic risk policy alone can publish a confirmed paper decision. A paper-order service owns the separate simulated ledger. No core component can execute a financial order.

## Conditional forecasting and paper simulation

```mermaid
flowchart LR
    A["Eligible event and quote history"] --> B["As-of features"]
    B --> C["Research model and locked evaluation"]
    C --> D["Reviewed and approved model"]
    D --> E["Forecast with horizon and uncertainty"]
    E --> F["Deterministic paper risk checks"]
    Q["Fresh entitled quote and paper positions"] --> F
    F -->|"Pass"| G["Separate paper alert outbox"]
    F -->|"Abstain or fail"| N["NO_SIGNAL with reasons"]
    U["Authorized paper order"] --> L["Simulated fill and ledger"]
    L --> Q
```

The news alert and PaperSignal are separate outcomes. A confirmed PaperSignal is informational to the operator. The ledger operates on authorized simulated orders only. Model approval and position limits must come from the evaluated extension. See [extension roadmap](ROADMAP.md#conditional-extensions).

## Architecture decisions and evidence

See [decision register](DECISIONS_AND_RISKS.md) for candidate choices and rollback, [contracts](CONTRACTS.md) for data ownership, and [verification](VERIFICATION.md) for the architecture review checkpoints. Each deployment change records the operational concern, evidence and review result.
