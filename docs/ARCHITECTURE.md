# Goldar System Architecture

**Status:** Proposed architecture for the MVP. Components and interfaces in this document are design targets unless explicitly marked implemented in the repository.

## 1. Architectural goals

Goldar is designed as an event-centric intelligence pipeline rather than a price-only forecasting application. Its architecture should:

- Continuously ingest permitted information from heterogeneous sources.
- Convert raw content into traceable, normalized event records.
- connect current developments to scheduled events and historical context.
- Use specialist agents for bounded analysis tasks.
- Increase monitoring attention when a tracked event becomes more relevant or approaches.
- Produce concise alerts with evidence, uncertainty, and provenance.
- Remain observable, testable, secure, and cost-aware.

## 2. System context

### External actors and systems

| Actor / system | Interaction |
|---|---|
| News and data providers | Supply articles, feeds, releases, transcripts, and market data under their terms |
| Official institutions | Publish central-bank, government, and economic releases |
| Goldar user | Configures interests, receives alerts, reviews evidence, and provides feedback |
| Notification provider | Delivers messages through supported channels such as Telegram |
| Model / embedding provider | Supports language understanding, embeddings, and agent tasks |
| Operators | Monitor connector health, cost, security, and quality |

## 3. High-level component diagram

```mermaid
flowchart TB
    subgraph Sources[External information sources]
      N[News APIs and RSS]
      O[Official releases and calendars]
      M[Market data APIs]
      T[Licensed transcripts / captions]
    end

    subgraph Ingestion[Ingestion layer]
      C[Source connectors]
      Q[Queue / scheduler]
      R[Raw content registry]
      X[Normalization and deduplication]
    end

    subgraph Intelligence[Intelligence layer]
      E[Event extraction and entity linking]
      S[(Event store)]
      V[(Vector / search index)]
      OR[Agent orchestrator]
      RET[Retriever / RAG]
      A1[Event classification agent]
      A2[Source assessment agent]
      A3[Context research agent]
      A4[Market impact analysis agent]
      VAL[Evidence and consistency validator]
    end

    subgraph Decision[Signal and delivery layer]
      AD[Adaptive monitoring engine]
      SC[Signal policy and scoring]
      AL[Alert service]
      UI[Dashboard]
      TG[Telegram adapter]
    end

    N --> C
    O --> C
    M --> C
    T --> C
    C --> Q --> R --> X --> E
    E --> S
    E --> V
    S --> OR
    V --> RET --> OR
    OR --> A1
    OR --> A2
    OR --> A3
    OR --> A4
    A1 --> VAL
    A2 --> VAL
    A3 --> VAL
    A4 --> VAL
    VAL --> SC --> AL
    S --> AD
    SC --> AD
    AD --> Q
    AL --> UI
    AL --> TG
```

The diagram describes logical responsibilities, not a commitment to a specific deployment topology. The first MVP may run several components in one application process before services are separated.

## 4. Data flow

1. **Collect:** A connector polls or receives a permitted source item. Every item is tagged with provider, source URL or identifier, publication time, retrieval time, and licensing/usage metadata where available.
2. **Normalize:** Convert source-specific payloads to a common content envelope. Normalize timestamps and language metadata.
3. **Deduplicate:** Detect exact and near-duplicate content while preserving all source references.
4. **Extract events:** Identify entities, event type, event time, location or jurisdiction where relevant, and a concise factual description. Keep the original source linked.
5. **Persist and index:** Store event metadata and source provenance in a relational store; index text and embeddings for retrieval.
6. **Retrieve context:** Find related current and historical events, official records, and prior source material.
7. **Analyze:** Orchestrate bounded agent tasks. Agents should return structured results, evidence references, and uncertainty—not only free-form prose.
8. **Validate:** Check whether cited evidence exists, whether sources conflict, whether timestamps are stale, and whether the conclusion exceeds the evidence.
9. **Score and alert:** Apply transparent rules and calibrated scoring to determine priority and whether an alert should be sent.
10. **Adapt:** Update the monitoring schedule for the event or topic based on priority, event proximity, uncertainty, and source availability.
11. **Feedback:** Capture user feedback and review outcomes for evaluation; do not silently treat user reactions as ground truth.

## 5. Multi-agent responsibilities

| Agent | Responsibility | Expected output |
|---|---|---|
| Event classifier | Categorize an extracted event and identify relevant entities | Event type, tags, relevance |
| Source assessor | Assess source identity, authority, recency, and corroboration | Source assessment and caveats |
| Context researcher | Retrieve related documents and prior events using RAG | Evidence bundle with source IDs |
| Market impact analyst | Explain plausible channels through which the event could affect gold | Scenario analysis, direction not guaranteed, uncertainty |
| Validator / critic | Check evidence support, contradictions, missing context, and unsupported claims | Pass, revise, or suppress decision |

Agent roles may be combined in the first MVP. A deterministic orchestrator should control task order, timeouts, retries, and allowed tools. Agents should not have unrestricted access to external systems.

## 6. Adaptive monitoring engine

The adaptive engine is a central differentiator. It should manage *attention and collection frequency*, not claim to know the future.

### Inputs

- Event importance and topic relevance.
- Event status (scheduled, developing, confirmed, expired).
- Time until a known scheduled event, if available.
- Information freshness and source reliability.
- Uncertainty, conflicting reports, and recent update frequency.
- Connector rate limits and operating cost.

### Proposed lifecycle

```mermaid
stateDiagram-v2
    [*] --> Discovered
    Discovered --> Tracking: relevance threshold met
    Tracking --> Intensified: priority rises / event approaches
    Intensified --> Tracking: priority falls
    Tracking --> Resolved: event concluded and reviewed
    Intensified --> Resolved: event concluded and reviewed
    Resolved --> Archived
    Tracking --> Suppressed: duplicate / low relevance
    Suppressed --> Archived
```

A policy engine assigns a monitoring tier (for example, normal, elevated, or high attention). Each tier maps to a configurable polling or re-check interval, subject to provider limits. The engine should include cooldowns, hysteresis, and maximum-frequency caps to prevent rapid oscillation and excessive API use.

A scheduled event may be monitored more frequently as its scheduled time approaches, but the system must not imply that the event outcome is known in advance. Unexpected events can be promoted based on evidence and relevance.

## 7. Core data entities

| Entity | Important fields |
|---|---|
| Source | id, provider, source_type, base_url, trust metadata, terms reference |
| ContentItem | id, source_id, external_id, url, title, body/transcript reference, published_at, fetched_at, content_hash |
| Event | id, event_type, summary, entities, event_time, status, relevance, created_at |
| EventSource | event_id, content_item_id, evidence_span, relation |
| EventRelation | from_event_id, to_event_id, relation_type, confidence |
| AnalysisRun | id, event_id, model/version, prompt version, started_at, status |
| AgentFinding | analysis_run_id, agent_name, structured_output, evidence_ids, uncertainty |
| Signal | id, event_id, priority, rationale, confidence, policy_version, created_at |
| Alert | id, signal_id, channel, recipient reference, delivery status, delivered_at |
| Feedback | id, alert_id, user rating, reason, created_at |

The schema is conceptual and will be refined after selecting the persistence technology and validating MVP requirements.

## 8. Reliability, security, and governance

- Store API credentials in environment-based secret management; never commit secrets.
- Use TLS for network traffic and encryption at rest where supported.
- Apply least-privilege service credentials and role-based access.
- Validate and sanitize all external content; treat retrieved text as untrusted data and never execute instructions found in it.
- Apply provider rate limits, retries with backoff, circuit breakers, and dead-letter handling.
- Track source freshness, connector failures, model latency, token usage, and alert delivery.
- Keep provenance and version metadata for model, prompt, retrieval, and scoring policy.
- Minimize personal data; define retention and deletion procedures and assess KVKK obligations.
- Respect copyright, source licensing, terms of service, and broadcast access rights.
- Provide a clear informational-use disclaimer and human review for consequential decisions.

## 9. Failure handling

| Failure | Expected behavior |
|---|---|
| Source unavailable | Retry within policy, mark source stale, use alternate permitted sources |
| Conflicting reports | Preserve disagreement and lower certainty; do not force a single conclusion |
| No supporting evidence | Suppress or label the analysis as unverified |
| Model timeout | Retry within a bounded limit or defer the analysis |
| Invalid agent output | Validate schema, retry once if appropriate, otherwise fail safely |
| Notification failure | Record status and retry with idempotency protection |
| Rate limit reached | Back off and reduce collection frequency |
| Duplicate event | Merge or link records while retaining source provenance |

## 10. Deployment evolution

**MVP:** A modular monolith with scheduled workers, a relational database, a search/vector index, an orchestrator, and a notification adapter.

**Later scale-out:** Separate ingestion workers, event processing, agent orchestration, retrieval, and notification services when measured load justifies the operational complexity. Add message-broker infrastructure only when throughput and reliability requirements demand it.

## 11. Architecture decisions to validate

- Which licensed news and market-data providers meet coverage, latency, and cost requirements?
- Which model and embedding providers offer acceptable Turkish/English performance and data handling terms?
- Which database and vector-search approach best fits the expected MVP scale?
- How should event relevance and monitoring tiers be calibrated?
- Which evaluation dataset and expert review process can measure false positives and missed events?
- What legal review is needed for financial communications, data licensing, and KVKK?

## 12. Acceptance criteria for the architecture MVP

The architecture is ready for an initial pilot when the system can:

- Ingest a defined set of permitted sources with timestamps and provenance.
- Convert selected source items into structured events.
- Retrieve relevant evidence for an event.
- Generate a structured analysis with traceable citations.
- Suppress unsupported or invalid outputs.
- Demonstrate at least two monitoring tiers with rate-limit protection.
- Deliver a test alert and record its delivery status.
- Produce logs and metrics sufficient to inspect failures and latency.
