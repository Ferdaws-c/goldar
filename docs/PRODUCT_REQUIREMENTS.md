# Product Requirements

This document defines the Goldar MVP scope and keeps the requirements IDs used by [verification](build/VERIFICATION.md) and the [traceability matrix](build/traceability.csv). See the [build guide](build/README.md) for implementation details, source approvals and phase milestones.

## 1. Product vision

Goldar aims to help users understand developments that may influence the gold market by continuously organizing relevant information into traceable events and evidence-backed decision-support alerts.

## 2. Users

- Individual gold investors and market followers.
- Financial analysts and researchers.
- Gold-trading and jewellery businesses.
- Professional users who need structured monitoring of gold-relevant events.

## 3. User problem

Relevant information is distributed across news services, official announcements, economic calendars, and market data. Users must manually follow sources, identify repeated or conflicting reports, connect related developments, and decide which items deserve attention.

## 4. Product goals

1. Reduce the effort required to follow multiple permitted information sources.
2. Convert unstructured information into structured, searchable events.
3. Provide contextual analysis supported by identifiable sources.
4. Prioritize developing and upcoming events through adaptive monitoring.
5. Deliver timely, understandable alerts while preserving uncertainty and human oversight.

## 5. Non-goals

- Guaranteeing gold-price predictions or investment returns.
- Providing personalized investment advice.
- Automatically executing trades or managing customer funds.
- Bypassing paywalls, access controls, or source licensing restrictions.
- Treating generated model output as verified fact without evidence.

## 6. MVP functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Ingest content from a small set of permitted sources | Must |
| FR-02 | Normalize source payloads and retain timestamps/provenance | Must |
| FR-03 | Deduplicate repeated content | Must |
| FR-04 | Extract structured events from selected content | Must |
| FR-05 | Store events and linked source records | Must |
| FR-06 | Retrieve related evidence for an event | Must |
| FR-07 | Generate a structured, evidence-linked event analysis | Must |
| FR-08 | Validate source references and suppress unsupported claims | Must |
| FR-09 | Apply configurable monitoring tiers and provider rate limits | Must |
| FR-10 | Deliver test alerts through one supported channel | Should |
| FR-11 | Provide a basic event and alert review interface | Should |
| FR-12 | Capture user feedback for evaluation | Could |

## 7. Non-functional requirements

- **Reliability:** Connector failures must be visible and recoverable.
- **Traceability:** Each analysis should reference source records and processing versions.
- **Security:** Secrets, user settings, and any personal data must be protected.
- **Privacy:** Collect the minimum necessary personal data and define retention.
- **Performance:** Measure end-to-end ingestion-to-alert latency; set targets after baseline testing.
- **Cost control:** Track model/API usage and cap retries and monitoring frequency.
- **Maintainability:** Keep modules independently testable and document interfaces.
- **Explainability:** Separate source facts, model interpretation, and uncertainty.

## 8. User journey

1. User opens Goldar and chooses monitored topics or default gold-relevant coverage.
2. Goldar ingests permitted source information.
3. The platform extracts and groups related events.
4. Relevant events are enriched with retrieved context.
5. Specialist agents produce bounded analysis.
6. Evidence validation and alert policy decide whether to publish an informational alert or wait for more evidence.
7. User receives a notification and opens the evidence.
8. User reviews sources, uncertainty, and analysis, then optionally provides feedback.

## 9. MVP success measures

Measure event extraction precision/recall, duplicate rate, source attribution coverage, groundedness, false-alert rate, missed-event rate, alert latency, connector uptime, processing cost, and pilot-user usefulness. Establish numerical targets only after defining a representative evaluation dataset and baseline.

## 10. Assumptions and dependencies

- Source access is available through documented APIs, RSS, licensed feeds, or authorized transcripts.
- Provider terms permit the planned collection and storage.
- Model providers meet security and data-handling requirements. Existing MultiAgentic RAG components can be reused after rights, interface compatibility and benchmark results are reviewed.
- Financial-domain experts can review event categories and evaluation criteria.
- Users understand that alerts are informational and not guaranteed predictions.

Forecasting and paper simulation have [separate requirements and approval gates](build/ROADMAP.md#conditional-extensions). They are outside the core MVP.
