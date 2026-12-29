# Technical Design

**Status:** Proposed MVP design. Technology choices and interfaces are subject to implementation and evaluation.

## 1. Design scope

This document translates the Goldar architecture into implementable module boundaries. It does not assert that the modules already exist.

## 2. Proposed module boundaries

| Module | Responsibility |
|---|---|
| `connectors/` | Provider-specific polling, webhook, RSS, and API adapters |
| `ingestion/` | Common payload envelope, normalization, deduplication |
| `events/` | Event extraction, entity resolution, event relationships |
| `storage/` | Persistence, search, vector retrieval, migrations |
| `agents/` | Typed specialist agent tasks and prompt/model configuration |
| `orchestration/` | Workflow state, retries, timeouts, task routing |
| `monitoring/` | Event lifecycle and adaptive collection policy |
| `signals/` | Transparent scoring, thresholds, suppression rules |
| `notifications/` | Telegram and other delivery adapters |
| `api/` | User-facing API and configuration endpoints |
| `observability/` | Logs, metrics, tracing, evaluation records |

A modular monolith is recommended for the first MVP. The team should avoid premature microservice deployment.

## 3. Canonical content envelope

Every connector should map provider payloads to a common shape:

```json
{
  "id": "internal-content-id",
  "source_id": "provider-source-id",
  "external_id": "provider-item-id",
  "url": "https://example.com/item",
  "title": "Source headline",
  "text": "Permitted text or transcript excerpt",
  "language": "en",
  "published_at": "2026-01-01T10:00:00Z",
  "fetched_at": "2026-01-01T10:01:00Z",
  "content_hash": "sha256:...",
  "license_reference": "provider-terms-or-license-id"
}
```

Fields may be nullable where a provider does not supply them. Retrieval time must always be recorded. Store only the content permitted by the provider's terms.

## 4. Structured event contract

```json
{
  "event_id": "event-identifier",
  "event_type": "central_bank|inflation|geopolitical|market|other",
  "summary": "Neutral factual description of the event",
  "entities": ["entity-a"],
  "event_time": "2026-01-01T10:00:00Z",
  "status": "developing|scheduled|confirmed|resolved",
  "relevance": 0.0,
  "source_ids": ["internal-content-id"],
  "uncertainties": ["Details remain unconfirmed"]
}
```

The schema should be versioned. Model-generated fields must be distinguishable from source-provided facts.

## 5. Agent output contract

Agents should return machine-validated structured data:

```json
{
  "agent": "market_impact_analyst",
  "event_id": "event-identifier",
  "summary": "Evidence-bounded explanation",
  "possible_channels": [
    {
      "channel": "real_interest_rates",
      "explanation": "A possible transmission mechanism",
      "evidence_ids": ["internal-content-id"]
    }
  ],
  "confidence": 0.0,
  "uncertainties": ["Outcome and market response are uncertain"],
  "requires_human_review": true
}
```

Confidence values must be calibrated through evaluation before they are presented as probabilities. Until then, label them as qualitative or experimental confidence indicators.

## 6. Signal policy

Signal generation should combine transparent rules and model-assisted interpretation. The model should not independently decide that a trade must be made.

Candidate factors include:

- Event relevance to gold.
- Source authority and independent corroboration.
- Recency and freshness.
- Event status and time proximity.
- Novelty compared with already tracked information.
- Agreement or disagreement between agents.
- Evidence completeness.

The policy should output an alert priority and explanation, not a guaranteed price forecast. Thresholds must be calibrated using historical data and reviewed by a qualified domain expert.

## 7. Adaptive monitoring policy

Monitoring tiers should be configurable, not hard-coded into agent prompts. Example tier names:

| Tier | Meaning | Collection behavior |
|---|---|---|
| Normal | Routine monitoring | Standard provider-compliant schedule |
| Elevated | Relevant developing event | Increased checks within provider limits |
| High attention | Critical event or imminent scheduled release | Highest permitted check frequency and tighter review |

The scheduler must enforce provider quotas, minimum intervals, cooldowns, and idempotent jobs. A missing scheduled event outcome must never be inferred.

## 8. API sketch

Potential MVP endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| GET | `/events` | List and filter events |
| GET | `/events/{id}` | Event details and evidence |
| GET | `/signals` | List generated signals |
| GET | `/signals/{id}` | Signal rationale and provenance |
| POST | `/subscriptions` | Configure user alert preferences |
| POST | `/feedback` | Record user feedback |

Authentication, authorization, validation, rate limiting, and audit logging are required before exposing user-specific endpoints.

## 9. Quality and test strategy

- Unit tests for normalization, deduplication, schemas, scoring, and scheduling.
- Connector contract tests using fixtures and mocked provider responses.
- Integration tests for ingestion-to-event and event-to-alert workflows.
- Retrieval tests for relevance and source attribution.
- Agent evaluation for factuality, unsupported claims, and structured-output validity.
- Historical replay tests for alert timing, false positives, and missed events.
- Security tests for prompt injection in retrieved content, secret leakage, access control, and dependency vulnerabilities.
- Load and resilience tests for queue backlogs, provider outages, and notification retries.

## 10. Observability

Capture structured logs and metrics for connector success/failure, source freshness, queue depth, event extraction latency, retrieval latency, model usage/cost, validation failures, alert suppression, and notification delivery. Avoid logging secrets or unnecessary personal data.

## 11. Security requirements

- Keep secrets outside source control.
- Validate external payloads and treat source content as untrusted.
- Use least privilege and separate development/test/production credentials.
- Apply TLS, secure session handling, and appropriate encryption at rest.
- Maintain dependency updates and vulnerability scanning.
- Define data retention, deletion, backup, and incident-response procedures.
- Assess KVKK, provider licensing, and applicable financial-sector obligations before production use.

## 12. Open technical decisions

The team must select the implementation language/framework, database, vector store, model provider, embedding model, queue/scheduler, hosting environment, and licensed data providers after a small technical evaluation. Do not list a technology as implemented until it is present and tested in the repository.
