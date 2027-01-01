"""Group eligible headline observations without treating repeats as corroboration."""

import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256

from .event_rules import RULE_VERSION, Finding, Relevance, classify, normalize_headline
from .source_policy import FED_GRANT, SourceFailure
from .source_store import RETENTION, timestamp


@dataclass(frozen=True, slots=True)
class Report:
    """One immutable metadata revision with caller-established source lineage."""

    item_id: str
    revision: int
    source_id: str
    origin_id: str | None
    title: str
    canonical_url: str
    published_at: datetime | None
    received_at: datetime
    available_at: datetime
    event_ref: str | None = None


@dataclass(frozen=True, slots=True)
class EventCandidate:
    """An evidence-linked candidate, independent of calendar or alert policy."""

    event_id: str
    event_type: str
    entity: str | None
    relevance: Relevance
    verification: str
    reason_codes: tuple[str, ...]
    policy_claims: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    known_origins: tuple[str, ...]
    first_published_at: str | None
    available_at: str
    expires_at: str
    event_at: str | None = None
    materiality: str | None = None
    schema_version: int = 1
    rule_version: str = RULE_VERSION


def key_for(report: Report, finding: Finding) -> tuple[str, ...]:
    """Use trusted anchors before a conservative exact-title fallback."""
    if report.event_ref is not None:
        return ("reviewed", report.event_ref, finding.kind, finding.entity or "")
    if report.source_id == FED_GRANT.source_id:
        return ("official_release", report.source_id, report.canonical_url)
    if report.published_at is not None and finding.relevance in (Relevance.DIRECT, Relevance.INDIRECT):
        day = report.published_at.astimezone(UTC).date().isoformat()
        return ("exact_title", finding.kind, finding.entity or "", day, normalize_headline(report.title))
    return ("isolated", report.source_id, report.item_id)


def stable_id(key: tuple[str, ...]) -> str:
    """Return an opaque, reproducible cluster identifier."""
    return sha256(json.dumps(key, separators=(",", ":")).encode()).hexdigest()


def cluster_reports(reports: list[Report], *, as_of: datetime) -> list[EventCandidate]:
    """Select the latest eligible revision per source item and build candidates."""
    timestamp(as_of)
    revisions: dict[tuple[str, str, int], Report] = {}
    latest: dict[tuple[str, str], Report] = {}
    for report in reports:
        timestamp(report.available_at)
        timestamp(report.received_at)
        if report.available_at < report.received_at or report.revision < 1:
            raise SourceFailure("invalid_event_evidence", "The observation has inconsistent time or version metadata.")
        if report.published_at is not None:
            timestamp(report.published_at)
        if not report.received_at <= as_of < report.received_at + RETENTION or report.available_at > as_of:
            continue
        key = (report.source_id, report.item_id)
        identity = (*key, report.revision)
        if identity in revisions and revisions[identity] != report:
            raise SourceFailure("conflicting_event_evidence", "An observation revision has conflicting values.")
        revisions[identity] = report
        previous = latest.get(key)
        if previous is None or previous.revision < report.revision:
            latest[key] = report

    clusters: dict[tuple[str, ...], list[tuple[Report, Finding]]] = defaultdict(list)
    for report in latest.values():
        finding = classify(report.title, fed_origin=report.source_id == FED_GRANT.source_id)
        clusters[key_for(report, finding)].append((report, finding))
    return sorted(
        (_candidate(key, members) for key, members in clusters.items()),
        key=lambda event: (event.available_at, event.event_id),
        reverse=True,
    )


def _candidate(key: tuple[str, ...], members: list[tuple[Report, Finding]]) -> EventCandidate:
    reports, findings = zip(*members)
    reasons = {f.reason for f in findings}
    claims = tuple(sorted({f.policy_claim for f in findings if f.policy_claim}))
    labels = {f.relevance for f in findings}
    if len(claims) > 1:
        relevance, verification = Relevance.NEEDS_REVIEW, "DISPUTED"
        reasons.add("conflicting_policy_claims")
    elif len(labels) > 1:
        relevance, verification = Relevance.NEEDS_REVIEW, "PENDING"
        reasons.add("mixed_relevance")
    else:
        relevance, verification = findings[0].relevance, "PENDING"
    origins = {r.origin_id for r in reports if r.origin_id}
    published = [r.published_at for r in reports if r.published_at is not None]
    return EventCandidate(
        event_id=stable_id(key), event_type=findings[0].kind, entity=findings[0].entity,
        relevance=relevance, verification=verification, reason_codes=tuple(sorted(reasons)),
        policy_claims=claims,
        evidence_ids=tuple(sorted(f"{r.source_id}:{r.item_id}:{r.revision}" for r in reports)),
        known_origins=tuple(sorted(origins)),
        first_published_at=timestamp(min(published)) if published else None,
        available_at=timestamp(max(r.available_at for r in reports)),
        expires_at=timestamp(min(r.received_at + RETENTION for r in reports)),
    )
