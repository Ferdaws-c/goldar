"""G05 regression tests for rules, provenance, corrections and typed event storage."""

import json
import os
import subprocess
import sys
import unittest
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from goldar.event_clustering import cluster_reports
from goldar.event_rules import Relevance, classify
from goldar.event_store import EventStore
from goldar.events import load_demo
from goldar.fed_rss import FeedBatch, FeedCursor, FeedItem, utc_now
from goldar.source_policy import FED_GRANT, SourceFailure
from goldar.source_store import RETENTION, SourceStore


class ClassificationTest(unittest.TestCase):
    """Assert the baseline's declared labels and conservative grouping boundaries."""

    def setUp(self) -> None:
        self.now, self.reports, self.expected = load_demo()
        self.by_id = {row.item_id: row for row in self.reports}

    def groups(self, *ids: str):
        """Group selected synthetic observations at the fixture cutoff."""
        return cluster_reports([self.by_id[item] for item in ids], as_of=self.now)

    def test_labeled_english_and_turkish_sample(self) -> None:
        for report in self.reports:
            with self.subTest(item=report.item_id):
                finding = classify(report.title, fed_origin=report.source_id == FED_GRANT.source_id)
                self.assertEqual(finding.relevance, self.expected[report.item_id])
                self.assertTrue(finding.reason)

    def test_syndication_does_not_increase_known_origin_count(self) -> None:
        event, = self.groups("fed-release", "fed-mirror")
        self.assertEqual(event.relevance, Relevance.INDIRECT)
        self.assertEqual(event.evidence_ids, ("fed_monetary_policy:fed-release:1", "mirror-wire:fed-mirror:1"))
        self.assertEqual(event.known_origins, ("fed-board",))
        self.assertEqual(event.verification, "PENDING")
        self.assertEqual(event.policy_claims, ("cut",))

    def test_exact_headline_groups_but_distinct_days_do_not(self) -> None:
        events = self.groups("gold-report", "gold-copy", "gold-later")
        self.assertEqual(len(events), 2)
        self.assertEqual(sorted(len(event.evidence_ids) for event in events), [1, 2])
        self.assertTrue(all(event.known_origins == ("wire-main",) for event in events))

    def test_distinct_official_links_stay_distinct(self) -> None:
        first = replace(self.by_id["fed-release"], event_ref=None)
        second = replace(first, item_id="second-release", canonical_url=first.canonical_url + "-second")
        self.assertEqual(len(cluster_reports([first, second], as_of=self.now)), 2)

    def test_conflicting_claims_are_retained_together_for_review(self) -> None:
        event, = self.groups("conflict-raise", "conflict-cut")
        self.assertEqual(event.relevance, Relevance.NEEDS_REVIEW)
        self.assertEqual(event.verification, "DISPUTED")
        self.assertEqual(event.policy_claims, ("cut", "hike"))
        self.assertIn("conflicting_policy_claims", event.reason_codes)
        self.assertEqual(len(event.evidence_ids), 2)

    def test_later_revision_is_ineligible_before_capture(self) -> None:
        first = self.by_id["fed-release"]
        later = replace(first, revision=2, title="Fed raises rates at its policy meeting",
                        available_at=self.now + timedelta(minutes=15))
        event, = cluster_reports([later, first, first], as_of=self.now)
        self.assertEqual(event.policy_claims, ("cut",))
        revised, = cluster_reports([first, later], as_of=later.available_at)
        self.assertEqual(revised.event_id, event.event_id)
        self.assertEqual(revised.policy_claims, ("hike",))
        self.assertEqual(revised.evidence_ids, ("fed_monetary_policy:fed-release:2",))

    def test_unknown_origin_never_counts_as_corroboration(self) -> None:
        event, = self.groups("reserve-rumor")
        self.assertEqual(event.known_origins, ())
        self.assertEqual(event.verification, "PENDING")
        self.assertEqual(event.relevance, Relevance.NEEDS_REVIEW)

    def test_conflicting_observation_revision_fails_closed(self) -> None:
        first = self.by_id["fed-release"]
        with self.assertRaises(SourceFailure) as result:
            cluster_reports([first, replace(first, title="Conflicting title")], as_of=self.now)
        self.assertEqual(result.exception.code, "conflicting_event_evidence")

    def test_cluster_order_and_identifiers_are_reproducible(self) -> None:
        events = cluster_reports(self.reports, as_of=self.now)
        self.assertEqual(len(events), 9)
        self.assertEqual(events, cluster_reports(list(reversed(self.reports)), as_of=self.now))


class EventStoreTest(unittest.TestCase):
    """Run both the durable event contract and the public Windows CLI."""

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name)
        self.now, self.reports, _ = load_demo()
        self.store = EventStore(self.path / "events.sqlite3")

    def test_durable_revision_is_idempotent_and_history_reopens(self) -> None:
        first = self.reports[0]
        candidate, = cluster_reports([first], as_of=self.now)
        self.assertEqual(self.store.publish([candidate], as_of=self.now), 1)
        self.assertEqual(self.store.publish([candidate], as_of=self.now), 0)
        later_time = self.now + timedelta(minutes=15)
        later = replace(first, revision=2, title="Fed holds rates", available_at=later_time)
        revised, = cluster_reports([first, later], as_of=later_time)
        self.assertEqual(self.store.publish([revised], as_of=later_time), 1)
        reopened = EventStore(self.store.path)
        rows = reopened.history(candidate.event_id, as_of=later_time)
        self.assertEqual([row["revision"] for row in rows], [1, 2])
        self.assertEqual([row["policy_claims"] for row in rows], [["cut"], ["hold"]])
        self.assertEqual(len(reopened.history(candidate.event_id, as_of=self.now)), 1)
        self.assertNotIn(b"Fed holds rates", self.store.path.read_bytes())

    def test_stale_analysis_cannot_overwrite_a_newer_snapshot(self) -> None:
        self.store.publish([], as_of=self.now)
        with self.assertRaises(SourceFailure) as result:
            self.store.publish([], as_of=self.now - timedelta(seconds=1))
        self.assertEqual(result.exception.code, "stale_event_snapshot")

    def test_expired_history_is_hidden(self) -> None:
        candidate, = cluster_reports(self.reports[:1], as_of=self.now)
        self.store.publish([candidate], as_of=self.now)
        self.assertEqual(self.store.history(candidate.event_id, as_of=self.now + RETENTION), [])

    def test_demo_and_retained_fed_cli_entry_points(self) -> None:
        argv = [sys.executable, "-B", "-m", "goldar.events"]
        env = {**os.environ, "LOCALAPPDATA": str(self.path)}
        demo = json.loads(subprocess.check_output([*argv, "--demo"], env=env, text=True, timeout=12))
        self.assertEqual((demo["mode"], demo["input_reports"], demo["event_count"]), ("synthetic_fixture", 12, 9))
        self.assertFalse((self.path / "Goldar").exists())

        now = utc_now()
        source = SourceStore(self.path / "Goldar" / "sources.sqlite3", clock=lambda: now)
        run = source.claim()
        source.commit(run, FeedBatch((
            FeedItem(
                FED_GRANT.source_id, FED_GRANT.grant_id, "fixture-fed",
                "https://www.federalreserve.gov/newsevents/pressreleases/monetary20270101a.htm",
                "Federal Reserve issues FOMC statement", None, now, now,
            ),
        ), 0, FeedCursor(), False, now))
        output = json.loads(subprocess.check_output(argv, env=env, text=True, timeout=12))
        self.assertEqual(output["event_count"], 1)
        self.assertEqual(output["events"][0]["relevance"], "INDIRECT")
        latest = json.loads(subprocess.check_output(
            [*argv, "--history", output["events"][0]["event_id"]], env=env, text=True, timeout=12,
        ))
        self.assertEqual(len(latest["revisions"]), 1)
