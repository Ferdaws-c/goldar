# Goldar

**Autonomous Gold Market Intelligence and Decision-Support System**

Goldar is a planned AI-powered platform for monitoring information that may influence the gold market, converting fragmented information into structured events, and producing explainable, source-backed alerts for human decision-makers.

> **Project status:** Early-stage project / architecture and MVP planning. Features described as planned are not claims of an implemented or validated production system.

## Why Goldar?

Gold-market participants face a continuous stream of economic releases, central-bank communications, geopolitical developments, financial news, and market data. Following each source independently makes it difficult to connect related events and identify which developments deserve attention.

Goldar aims to address this information overload through an event-centric intelligence workflow:

1. Ingest information from permitted news, official, and market-data sources.
2. Normalize and deduplicate incoming content.
3. Extract structured events and attach provenance.
4. Retrieve relevant context from trusted sources and historical event records.
5. Coordinate specialist AI agents to assess relevance, corroboration, uncertainty, and potential gold-market implications.
6. Adapt monitoring intensity as a tracked event approaches or develops.
7. Deliver concise, explainable alerts through a dashboard and/or messaging integration.

Goldar is a **decision-support tool**, not an investment adviser, trading system, or guarantee of price direction or returns.

## Core capabilities (planned)

- **Multi-source ingestion:** Connectors for licensed APIs, official publications, news feeds, and available market data.
- **Event extraction:** Turn unstructured content into timestamped, structured event records.
- **Multi-agent analysis:** Separate tasks such as classification, source assessment, context retrieval, and impact analysis.
- **RAG context:** Ground analysis in retrieved documents and preserve citations/provenance.
- **Adaptive monitoring:** Prioritize follow-up collection based on event importance, uncertainty, and proximity to a known event.
- **Evidence-backed alerts:** Show what happened, why it matters, supporting sources, confidence/uncertainty, and timestamps.
- **Human oversight:** Keep the user responsible for interpreting information and making financial decisions.

## High-level architecture

```mermaid
flowchart TD
    A[News, official releases, market data] --> B[Source connectors]
    B --> C[Ingestion and normalization]
    C --> D[Deduplication and event extraction]
    D --> E[Event store and search index]
    E --> F[Orchestration layer]
    F --> G[Context retrieval / RAG]
    F --> H[Specialist AI agents]
    G --> H
    H --> I[Evidence and consistency checks]
    I --> J[Signal scoring and alert policy]
    J --> K[Dashboard / Telegram notifications]
    L[Monitoring scheduler] --> B
    J --> L
    M[Human review and feedback] --> F
```

See [Architecture](docs/ARCHITECTURE.md) for the detailed component design and [Technical Design](docs/TECHNICAL_DESIGN.md) for proposed interfaces, data structures, and controls.

Start with the [build documentation](docs/build/README.md) for the module cards, source references, and milestone roadmap.

## Repository structure

```text
goldar/
├── README.md
└── docs/
    ├── ARCHITECTURE.md
    ├── TECHNICAL_DESIGN.md
    ├── PRODUCT_REQUIREMENTS.md
    └── DEVELOPMENT_ROADMAP.md
```

The repository currently establishes the product and engineering documentation baseline. Implementation modules will be added incrementally and documented as they become available.

## Development principles

- **Evidence first:** Every material alert should be traceable to source material.
- **Separate facts from interpretation:** Clearly distinguish reported facts, model-generated analysis, and uncertainty.
- **No fabricated certainty:** Missing, conflicting, or stale information must be surfaced.
- **Human-in-the-loop:** Goldar informs users; it does not autonomously execute trades.
- **Modular engineering:** Keep ingestion, event processing, retrieval, agent orchestration, scoring, and delivery independently testable.
- **Security and privacy:** Protect credentials, minimize personal data, and assess applicable KVKK and licensing requirements.
- **Reproducibility:** Version prompts, models, source records, and evaluation datasets where practical.

## Initial evaluation plan

The MVP should be evaluated against a curated set of historical gold-relevant events and then a controlled live-feed pilot. Initial metrics include:

- Event extraction precision and recall.
- Source attribution coverage.
- Duplicate-event rate.
- Alert latency.
- False-alert rate and missed-event rate.
- Groundedness of generated summaries.
- Connector availability and processing cost.
- User-rated usefulness and clarity.

Targets should be set after a baseline dataset and initial measurements exist. No performance figures are claimed at this stage.

## Data, legal, and safety notes

Data connectors must comply with source terms, licensing, rate limits, and applicable law. Live broadcast ingestion is conditional on lawful access to a stream, transcript, captions, or licensed provider. Goldar must not bypass access controls or redistribute copyrighted content without authorization.

The system should avoid collecting personal data unless necessary. Where personal data is processed, the team will assess KVKK obligations, lawful basis, retention, access controls, and data-subject rights. Financial outputs should be clearly labelled as informational decision support and should not promise returns.

## Team

- **Ferdaws Qaem** — Product direction, project coordination, requirements, architecture and documentation.
- **Mohamad Amer Altesheh** — Technical development, integration and implementation.
- Both team members contribute to design, development, testing and review.

The team are Computer Engineering students at Istanbul Kültür University and report experience in AI, multi-agent RAG projects, machine learning, data science, cybersecurity, and software documentation and standards. The team has also participated in a Microsoft AI internship program.

## Getting involved

This repository is currently the documentation and planning baseline. Implementation contributions, architecture decisions, and test results should be recorded as modules are developed.

For questions or collaboration, open a GitHub issue.

## Disclaimer

Goldar is an experimental software project. It does not provide personalized investment advice, execute trades, or guarantee market predictions or financial outcomes. Users must independently verify information and make their own decisions.
