# Interfaces and data contracts

All names describe a proposed v1 contract. Use this page as the design reference for field names and interface behavior. Increment schema versions for breaking changes and define migration, compatibility and rollback before consumers switch.

## Common record semantics

Use stable opaque IDs, version numbers, `schema_version`, UTC RFC 3339 timestamps with offsets, source IDs and correlation IDs. Save vendor-original units and time zone when provided. `published_at` is publisher time, `received_at` is collection time, and `available_at` is the earliest verified time selectable for the stated replay mode. For captured live data, eligibility cannot precede receipt and applicable host checks. For historical replay, document independent evidence for a historical availability time, or mark it unknown and exclude it from model features. A date-only release cannot create an invented intraday timestamp. Keep corrections as new immutable revisions. Null explicitly means unknown.

| Record | Required v1 fields and contract |
|---|---|
| **SourceGrant** | `source_id, terms_url, checked_at, approval_state, approved_hosts, modes, allowed_fields, usage_rights, quotas, retention, approver`. Usage rights separately cover fetch, retention, embedding, model use, display and redistribution. Fail closed on unknown or expired approval. |
| **ContentItem** | `item_id, source_id, external_id, canonical_url, revision, published_at, received_at, available_at, lang, content_hash, license_ref, permitted_payload_ref`. Identity is scoped to provider. Never index a field its grant excludes. |
| **MarketObservation** | `observation_id, instrument_id, kind, unit, observed_at, available_at, received_at, source_id, quality`. For quotes add bid/ask or indicative mid, market status and timestamp. Distinguish spot, benchmark and futures. |
| **CalendarRelease** | `schedule_id, event_type, authority, scheduled_at, status, revision, source_ref`. Optional actual and licensed expectation have separate timestamps and provenance. A reschedule keeps prior state. |
| **NewsEvent** | `event_id, revision, event_type, event_at, available_at, cluster_id, relevance, verification, materiality, evidence_ids, reason_codes`. Relevance enum is DIRECT, INDIRECT, UNRELATED or NEEDS_REVIEW. Verification enum is PENDING, VERIFIED, DISPUTED or REJECTED. Opinions stay distinct from facts. |
| **EvidenceBundle** | `bundle_id, event_id, event_revision, as_of, records[]`. Records contain source item/revision, passage locator or field, `available_at`, rights reference and allowed excerpt. Every returned item is authorized, versioned and eligible at the cutoff. |
| **AgentFinding** | `run_id, bundle_id, event_revision, role, model_version, prompt_version, facts[], interpretations[], contradictions[], uncertainty, disposition`. Every material claim has evidence IDs. The output cannot alter source rights, schedules, risk or delivery. |
| **EventAlert** | `alert_id, event_id, event_revision, alert_type, issued_at, expires_at, priority, evidence_ids, summary, policy_version`. Type is NEWS or CORRECTION. Publisher and decision policy are attributable. |
| **OutboxEntry** | `outbox_id, alert_id, channel, destination_ref, status, attempts, next_attempt_at, expires_at, external_message_id`. Unique logical key per alert/type/destination. Model never chooses destination. |
| **JobRun** | `job_id, provider, job_type, schedule_revision, cursor, lease_until, attempt, state, last_success_at`. Retry and restart preserve the cursor and job identity. Busy leases expire safely. |

### Web/API surface

G01 implements the loopback dashboard at `GET /` and `GET /health`. Health returns `status`, `mode`, `version`, `revision`, `started_at`, and `checked_at`. Times are UTC, and `revision` is the Git HEAD or `null` when unavailable. In fixture mode `status=ok` means the web process is responding. Feed observations and future trading capabilities have separate evidence.

G04 adds `GET /sources` for the loopback Source Desk. It returns `checked_at`, a `source` summary, up to 25 `records` per page, and `next_cursor`. Pass `?cursor=<next_cursor>` for the next page. The source includes publisher, saved-data mode, freshness, last successful feed check, latest attempt, retry state, and record counts. The releases contain the latest retained revision of each canonical item, the original Fed URL, and publication, receipt and availability timestamps in UTC. The endpoint reads the SQLite snapshots without collecting or changing records. Freshness measures time since the last successful feed check, with a one-hour stale threshold for the manual MVP.

Later modules add loopback endpoints `GET /events`, `GET /events/{event_id}`, and `GET /alerts`. Add settings, feedback and opt-in routes when their authorization model is defined. Mutation requires an authorized user and validation. Errors return a safe `code`, `message`, `correlation_id` and a retriable flag. Never embed upstream secrets or response bodies in errors shown to users.

### G02 Fed intake

`FeedItem` carries `source_id, license_ref, external_id, canonical_url, title, publisher_date_raw, published_at, received_at`. The record is source metadata. G03 assigns durable item identity, revisions and eligibility. `FeedBatch` carries the items, skip count, receipt time, 304 flag and candidate ETag/Last-Modified cursor. Advance validators only with the downstream batch commit. CLI runs are one-shot and leave validators uncommitted. The request budget is stored separately and charges each attempt before network I/O.

### G03 stored source records

`content_item` stores approved Fed metadata as immutable rows keyed by `(item_id, revision)`. The stable ID is scoped to the source and canonical release URL. The provider GUID and original publisher date are provenance. A change in title or normalized publication time creates a revision. An identical repeat keeps the original receipt and availability times. A material conflict within one response rejects the batch.

`source_checkpoint` stores the last successful feed receipt and candidate HTTP validators as one committed state. `job_run` tracks the manual intake lease and safe outcome. The records, checkpoint, and successful job state commit together. A 304 updates last success while preserving the committed cursor. A failed or abandoned run leaves that cursor available. The local source health and history queries apply the [retention boundary](evidence/G03-fed-storage.md#retention-and-identity).

### G05 event candidates

`py -3.13 -m goldar.events` reads eligible retained Fed metadata. Each candidate has a stable `event_id` that also identifies the cluster, an event type, entity, relevance, verification status, reason codes, known reporting origins, and evidence IDs scoped to source, item and revision. `event_at` and `materiality` stay unknown in G05. `first_published_at` and `available_at` refer to the input evidence. Saved revisions include the actual local analysis snapshot time. A reviewed synthetic reference can group distinct wording. In the live Fed adapter the approved release URL is the cluster anchor.

Persistence records changed candidates and their evidence references in `events.sqlite3`. It hides expired history and prunes on the next publish. Identical replays add no revision. Known reporting origins are provenance, and verification remains pending or disputed. See the [G05 report](evidence/G05-event-classification.md) for the rule scope and limits.

### Durable writes

Persist ingestion and its checkpoint in one local transaction or reconcile them with deterministic identities. Publishing an alert and its pending outbox row is atomic. Delivery uses durable leases plus idempotent local keys. External timeouts can leave uncertain delivery. Record `DELIVERY_UNKNOWN` and follow the documented retry rule. Retention/deletion applies to derived indexes and backups according to the source grant.

### Optional research and paper interfaces

[X01–X04 are conditional](ROADMAP.md#conditional-extensions). A `FeatureSnapshot` records the cutoff and maximum eligible input time. A `Forecast` adds model version, horizon, dataset/config IDs, uncertainty and research/promotion status. A `PaperSignal` references a forecast, eligible quote, policy and expiry. Paper orders and fills carry deterministic idempotency keys, amounts and currencies, exact decimal strings, source quote evidence and fees. The order, fill and ledger deltas commit atomically. Quantities are long-only and cash cannot go negative. A correction is a compensating entry. A stale quote, unavailable approved model or missing cost evidence gives `NO_SIGNAL` for the paper decision.

The reproducible illustrative fixture lives in [examples/fed-replay.json](examples/fed-replay.json). It is a scenario for tests and demos, with plausible values supplied for illustration.
