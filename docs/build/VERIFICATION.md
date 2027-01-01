# Verification and acceptance

Use this proposed matrix from the first module. Each test has a stable ID, expected outcome and accountable module. The two-person review reproduces one critical failure path per milestone. Record the actual test environment, revision, date, duration, output, redacted fixture/evidence reference and limitations. Reporting may mark a check PASS, FAIL, BLOCKED or justified N/A. Documentation existence is separate from test evidence.

## Requirements traceability

| Requirement | Observable acceptance | Test ID | Owner module |
|---|---|---|---|
| FR-01 · Permitted ingestion | An approved source yields a record, a denied source emits an explicit error without fetching content. | T-01 | G02 |
| FR-02 · Time and provenance | Source, original time, UTC availability and revision survive ingest and export. | T-02 | G03 |
| FR-03 · Duplicate handling | A repeat is idempotent and syndicated copies share one event without counting as independent sources. | T-03 | G03, G05 |
| FR-04 · Structured events | The fixture gold award, Fed surprise and disputed report receive expected classes with reasons. | T-04 | G05 |
| FR-05 · Event and source store | Event revisions and evidence survive restart and are queryable by ID. | T-05 | G03, G05 |
| FR-06 · Evidence retrieval | A valid earlier official record is retrievable. Later or unapproved records are excluded. | T-06 | G08 |
| FR-07 · Structured analysis | Known input produces approved structure with evidence IDs and uncertainty fields. | T-07 | G09 |
| FR-08 · Validation | Unknown IDs, unsupported claims, prompt injection, contradictions and unavailable vintages cause hold or rejection. | T-08 | G09, G10 |
| FR-09 · Monitoring | Reschedule, higher tier, cooldown, quota ceiling and restart behave under a controlled clock. | T-09 | G06, G11 |
| FR-10 · Alerts | One eligible event reaches an opted-in test chat. An expired retry and opted-out destination produce no send. | T-10 | G12 |
| FR-11 · Review UI | Local dashboard shows source and event status, citations, warnings, alert decision and freshness. | T-11 | G04, G07, G10, G12 |
| FR-12 · Feedback | Voluntary feedback is attributed separately from ground truth and can be removed under policy. | T-12 | G14, if approved |
| QR-01 · Reliability | Provider failure shows degraded state. Crash/restart resumes a durable checkpoint. Restore reconciles event and alert records. | T-13 | G03, G11, G14 |
| QR-02 · Security and privacy | Contents cannot expand tool privileges. Secrets and raw licensed text stay out of logs and artifacts. Test permissions, outbound hosts, retention and deletion. | T-14 | G02, G09, G12, G14 |
| QR-03 · Performance and resource budget | Record p50/p95 at allowed load, CPU/RAM/disk/runtime and API/model cost. Set thresholds before qualification using an approved baseline. | T-15 | G13, G14 |
| QR-04 · Reproducibility | A labeled replay reuses the same inputs, configuration hashes, versions and clock. Record any provider/model nondeterminism and tolerance. | T-16 | G01, G13, G15 |
| QR-05 · Maintainability and access | Fresh Windows install, clear degraded states, keyboard-readable UI and reviewed module contracts. | T-17 | G01, G04, G14, G15 |
| XR-01 · Forecast research | Frozen chronological splits, benchmark, ablation, costs and untouched holdout reproduce. | T-X01 | X01, X02 |
| XR-02 · Paper ledger | Exact fill/fee/position reconciliation and a duplicate request yielding one fill. | T-X02 | X03 |
| XR-03 · Paper signals | Successful eligible paper action vs stale quote, absent model or failed risk yielding NO_SIGNAL. | T-X03 | X04 |

The machine-readable rows are in [traceability.csv](traceability.csv). FR IDs are from the current PRD. QR and XR rows are proposed refinements. Formal adoption uses the team review in [standards and handoff](STANDARDS_AND_HANDOFF.md).

[G01 Windows setup evidence](evidence/G01-windows-setup.md) covers the initial runtime, launch path, browser screen, and safe failures for T-16 and T-17. Full replay and release verification come in the later modules listed above.

[G03 storage evidence](evidence/G03-fed-storage.md) covers T-02 provenance, the exact-repeat portion of T-03, the source storage portion of T-05, and the local restart and restore portion of T-13.

[G04 Source Desk evidence](evidence/G04-source-desk.md) covers the source-health, links, keyboard controls and offline-state portions of T-11 and T-17.

[G05 event evidence](evidence/G05-event-classification.md) covers event-level repeats and origin counting for T-03, bounded relevance labels for T-04, and persisted event candidates and evidence IDs for T-05. The hand-labeled examples are regression cases.

## Metrics

| Measure | Definition and comparison |
|---|---|
| Event precision/recall | Match a deduplicated event and class against reviewed labels on a time-split dataset. Report class counts and precision/recall separately for direct and indirect relevance. |
| Citation coverage and support | Coverage is material claims with at least one citation divided by all material claims. Support is the share of reviewed claims actually supported by the cited item. Existence and semantic support have separate checks. |
| False alerts and misses | Count alerting errors per verified event with explicit matching/dedup rules. Report misses against labeled material events and alert precision on a fixed evaluation window. |
| Latency and cost | Record provider publication-to-receipt where observable, then receipt-to-validation and validation-to-notification API acknowledgement. Report p50/p95, missing timestamps, rate-limit events, queue age and tokens or API spend. |
| Delivery and recovery | Track outcome by queued, sent, retryable, expired, permanent failure or unknown. Report duplicates and stale sends separately. |
| Forecast extension | Record out-of-sample MAE, Brier score or log loss and calibration, plus returns after costs, drawdown and signal coverage. Compare against simple prediction, cash and passive gold on identical dates/data. |

Start with lexical retrieval and single-pass evidence checks as the comparison. Freeze source permissions, label definitions, training/development split and untouched evaluation subset before measuring gains. Measure the same questions and report uncertainty. Keep modeled timing, fixture delivery and actual provider tests distinguishable. Report Turkish and English grounding and classification results separately if both languages are in the pilot. Qualify a model only prospectively. Protect the holdout after evaluation.

## Operational evidence

Use one correlation ID across collection, event processing and delivery. Capture source freshness, queue depth, per-stage latency, model usage and cost, suppression reasons, and delivery status. Omit credentials, raw licensed text and unnecessary personal information from telemetry. Check dependency updates, retention and restore procedures before release.

## Release evidence

Capture clean Windows install and normal-user run, allowed source fetch, scheduler recovery, restore, citation verification, Telegram test-chat boundaries, sustained resource use and independent review. Agree the pilot/endurance duration during G00/G14 and run it before declaring the gate passed. If retaining the earlier Aurum 72-hour release criterion, record its adoption and actual start/end evidence. The [final documentation checklist](STANDARDS_AND_HANDOFF.md) links each report to a revision and approval.
