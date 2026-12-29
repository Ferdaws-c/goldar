# Development Roadmap

**Status:** Proposed sequence. Dates and delivery estimates should be added after the team confirms its project schedule and available capacity.

## Phase 0 — Discovery and architecture

**Deliverables**
- Confirm MVP user stories and event categories.
- Select initial permitted data providers.
- Define event and source schemas.
- Decide initial database, model, and deployment approach.
- Record architecture decisions and risk register.

**Exit criteria:** Reviewed architecture, source feasibility checklist, and prioritized backlog.

## Phase 1 — Data ingestion foundation

**Deliverables**
- Implement a small number of source connectors.
- Normalize content and timestamps.
- Add deduplication and provenance storage.
- Add connector health and error logging.

**Exit criteria:** Repeatable ingestion with source attribution and recoverable failures.

## Phase 2 — Event intelligence

**Deliverables**
- Implement event extraction and classification.
- Store event-source relationships.
- Add event search and related-event retrieval.
- Create a labelled evaluation sample.

**Exit criteria:** Structured events can be inspected and traced to source content.

## Phase 3 — Multi-agent RAG workflow

**Deliverables**
- Implement bounded agent responsibilities.
- Add retrieval and evidence bundles.
- Validate structured outputs and citations.
- Add contradiction and uncertainty handling.

**Exit criteria:** Analysis output is structured, traceable, and suppressible when evidence is insufficient.

## Phase 4 — Adaptive monitoring and alerts

**Deliverables**
- Implement event lifecycle and monitoring tiers.
- Add scheduling, cooldowns, rate-limit enforcement, and idempotency.
- Implement signal policy and one notification channel.
- Add alert history and delivery status.

**Exit criteria:** Demonstrate at least two monitoring tiers and a complete test alert workflow.

## Phase 5 — Evaluation and pilot

**Deliverables**
- Replay selected historical events.
- Measure extraction, groundedness, latency, false alerts, and missed events.
- Run a controlled pilot with consenting users.
- Gather feedback and refine thresholds.

**Exit criteria:** MVP evaluation report, prioritized improvements, and documented known limitations.

## Roles

- **Ferdaws Qaem:** Product direction, requirements, project coordination, architecture documentation, and review.
- **Mohamad Amer Altesheh:** Technical implementation, integrations, and engineering tasks.
- **Shared:** Architecture decisions, testing, evaluation, and release review.

## Risk register

| Risk | Mitigation |
|---|---|
| Provider/API access changes | Use permitted alternative sources and connector abstraction |
| Copyright or licensing restrictions | Review terms, minimize retained content, preserve links and metadata |
| Incorrect or hallucinated analysis | RAG grounding, evidence validation, uncertainty, human review |
| False alerts or missed events | Historical replay, labelled evaluation, threshold calibration |
| Model/API cost escalation | Usage budgets, caching, bounded retries, tier-based scheduling |
| Prompt injection in source content | Treat retrieved content as untrusted data; isolate tools and validate outputs |
| Schedule or capacity constraints | Prioritize a narrow MVP and defer non-essential integrations |
| KVKK or financial regulatory uncertainty | Obtain qualified legal/compliance review before production |

## Project-end target

Deliver a tested MVP that ingests a defined set of permitted sources, extracts structured gold-relevant events, retrieves supporting context, generates validated evidence-backed analysis, adapts monitoring intensity, and delivers alerts through one channel. Production readiness and commercial claims require further security, legal, performance, and user validation.
