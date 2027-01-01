"""Verify G03 source history, checkpoints, retention and restart recovery."""

import os
import sqlite3
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from goldar.fed_rss import FeedBatch, FeedCursor, parse_feed
from goldar.ingest_fed import ingest
from goldar.source_policy import FED_GRANT, RequestBudget, SourceFailure
from goldar.source_store import LEASE, RETENTION, SourceStore, item_identity

START = datetime(2027, 1, 2, 12, tzinfo=UTC)
FIRST = FeedCursor('"first"', "Fri, 01 Jan 2027 19:00:00 GMT")
NEXT = FeedCursor('"second"')
URL = "https://www.federalreserve.gov/newsevents/pressreleases/monetary20270101a.htm"
XML = f"""<rss><channel><item><title>Fixture release</title><link>{URL}</link>
<guid>fixture-guid</guid><pubDate>Fri, 01 Jan 2027 19:00:00 GMT</pubDate>
<description>excluded payload marker</description></item></channel></rss>""".encode()


class SourceStoreTest(unittest.TestCase):
    """Run the persistence contract against a temporary disk database."""

    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "source store.sqlite3"
        self.now = START
        self.store = SourceStore(self.path, clock=lambda: self.now)
        self.item_id = item_identity(FED_GRANT.source_id, URL)

    def batch(self, cursor: FeedCursor = FIRST, **fields: object) -> FeedBatch:
        """Build a genuine parsed batch with an optional metadata change."""
        items, skipped = parse_feed(XML, FED_GRANT, self.now)
        return FeedBatch((replace(items[0], **fields),), skipped, cursor, False, self.now)

    def first(self) -> None:
        """Commit the initial fixture record and HTTP validators."""
        result = self.store.commit(self.store.claim(), self.batch())
        self.assertEqual((result.inserted, result.revised, result.duplicates), (1, 0, 0))

    def test_exact_replay_remains_one_record_after_reopen(self) -> None:
        self.first()
        original, = self.store.history(self.item_id)
        reopened = SourceStore(self.path, clock=lambda: self.now)
        self.now += timedelta(minutes=20)
        run = reopened.claim()
        self.assertEqual(run.cursor, FIRST)
        batch = self.batch(NEXT, external_id="same-url-new-guid")
        batch = replace(batch, items=batch.items * 2)
        self.assertEqual(reopened.commit(run, batch).duplicates, 2)
        self.assertEqual(reopened.history(self.item_id), [original])
        self.assertEqual(original["publisher_date_raw"], "Fri, 01 Jan 2027 19:00:00 GMT")
        self.assertEqual(original["published_at"], "2027-01-01T19:00:00.000000Z")
        self.assertEqual(original["received_at"], "2027-01-02T12:00:00.000000Z")
        self.assertGreaterEqual(original["available_at"], original["received_at"])
        self.assertEqual(original["license_ref"], FED_GRANT.grant_id)
        self.assertNotIn(b"excluded payload marker", self.path.read_bytes())

    def test_changed_title_and_reversion_create_ordered_revisions(self) -> None:
        self.first()
        self.now += timedelta(minutes=20)
        outcome = self.store.commit(self.store.claim(), self.batch(NEXT, title="Fixture correction"))
        self.assertEqual(outcome.revised, 1)
        self.now += timedelta(minutes=20)
        self.store.commit(self.store.claim(), self.batch())
        history = self.store.history(self.item_id)
        self.assertEqual([r["revision"] for r in history], [1, 2, 3])
        self.assertEqual([r["title"] for r in history], ["Fixture release", "Fixture correction", "Fixture release"])
        self.assertEqual(self.store.status()["items"], 1)

    def test_conflicting_same_batch_rolls_back_new_revision_and_cursor(self) -> None:
        self.first()
        self.now += timedelta(minutes=20)
        run = self.store.claim()
        batch = self.batch(NEXT, title="Fixture correction")
        with self.assertRaises(SourceFailure) as failure:
            self.store.commit(run, replace(batch, items=batch.items + self.batch().items))
        self.assertEqual(failure.exception.code, "conflicting_batch")
        self.store.fail(run, failure.exception)
        self.assertEqual(len(self.store.history(self.item_id)), 1)
        self.assertEqual(self.store.status()["last_error_code"], "conflicting_batch")
        self.assertEqual(self.store.claim().cursor, FIRST)

    def test_304_preserves_content_and_records_success(self) -> None:
        self.first()
        self.now += timedelta(minutes=20)
        run = self.store.claim()
        result = self.store.commit(run, FeedBatch((), 0, run.cursor, True, self.now))
        self.assertEqual((result.inserted, result.revised), (0, 0))
        self.assertEqual(self.store.status()["last_success_at"], "2027-01-02T12:20:00.000000Z")
        self.assertEqual(self.store.claim().cursor, FIRST)

    def test_failed_network_run_leaves_prior_checkpoint(self) -> None:
        self.first()
        self.now += timedelta(minutes=20)
        budget = RequestBudget(self.path.with_name("budget.sqlite3"))
        with patch("goldar.ingest_fed.collect_fed", side_effect=SourceFailure("source_timeout", "Timed out.")) as fetch:
            with self.assertRaises(SourceFailure):
                ingest(self.store, budget)
            fetch.assert_called_once_with(budget, FIRST)
        self.assertEqual(self.store.status()["last_attempt_state"], "failed")
        self.assertEqual(self.store.status()["last_success_at"], "2027-01-02T12:00:00.000000Z")
        self.assertEqual(self.store.claim().cursor, FIRST)

    def test_job_lease_recovers_and_stale_writer_cannot_finish(self) -> None:
        self.first()
        abandoned = self.store.claim()
        self.now += LEASE
        self.assertEqual(self.store.status()["last_attempt_state"], "interrupted")
        replacement = self.store.claim()
        self.assertEqual(replacement.cursor, FIRST)
        with self.assertRaises(SourceFailure) as failure:
            self.store.commit(abandoned, self.batch(NEXT))
        self.assertEqual(failure.exception.code, "intake_lease_lost")
        self.assertEqual(self.store.commit(replacement, self.batch(NEXT)).duplicates, 1)

    def test_concurrent_claims_have_one_owner(self) -> None:
        def attempt() -> str:
            try:
                return SourceStore(self.path, clock=lambda: self.now).claim().job_id
            except SourceFailure as error:
                return error.code
        with ThreadPoolExecutor(max_workers=4) as workers:
            results = list(workers.map(lambda _: attempt(), range(4)))
        self.assertEqual(results.count("intake_busy"), 3)
        self.assertEqual(sum(len(result) == 32 for result in results), 1)

    def test_retention_expires_metadata_and_old_known_releases_stay_out(self) -> None:
        self.first()
        self.now += RETENTION
        self.assertEqual(self.store.status()["items"], 0)
        self.assertEqual(self.store.history(self.item_id), [])
        self.assertNotIn(b"Fixture release", self.path.read_bytes())
        run = self.store.claim()
        self.assertEqual(run.cursor, FeedCursor())
        self.assertEqual(self.store.commit(run, self.batch()).expired, 1)

    def test_abort_during_commit_preserves_content_and_cursor_on_restart(self) -> None:
        self.first()
        self.now += timedelta(minutes=20)
        run = self.store.claim()
        # The child exits after writing a correction inside the real transaction.
        # The pending revision and cursor must both disappear on the next open.
        script = """
import os
from pathlib import Path
from datetime import datetime
from goldar.fed_rss import FeedBatch, FeedCursor, FeedItem
from goldar.source_policy import FED_GRANT
from goldar.source_store import IntakeRun, SourceStore

now = datetime.fromisoformat(os.environ["GOLDAR_CASE_TIME"])
store = SourceStore(Path(os.environ["GOLDAR_CASE_DB"]), clock=lambda: now)
run = IntakeRun(os.environ["GOLDAR_CASE_JOB"], FeedCursor('"first"', "Fri, 01 Jan 2027 19:00:00 GMT"))
item = FeedItem(FED_GRANT.source_id, FED_GRANT.grant_id, "fixture-guid",
    "https://www.federalreserve.gov/newsevents/pressreleases/monetary20270101a.htm",
    "Interrupted correction", None, None, now)
original = store._write_items
def interrupt(*args):
    original(*args)
    os._exit(17)
store._write_items = interrupt
store.commit(run, FeedBatch((item,), 0, FeedCursor('"second"'), False, now))
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script],
            env={**os.environ, "GOLDAR_CASE_TIME": self.now.isoformat(),
                 "GOLDAR_CASE_DB": str(self.path), "GOLDAR_CASE_JOB": run.job_id},
            capture_output=True, text=True, timeout=12,
        )
        self.assertEqual(result.returncode, 17, result.stderr)
        self.now += LEASE
        reopened = SourceStore(self.path, clock=lambda: self.now)
        self.assertEqual(reopened.status()["last_attempt_state"], "interrupted")
        self.assertEqual(reopened.claim().cursor, FIRST)
        self.assertEqual([r["title"] for r in reopened.history(self.item_id)], ["Fixture release"])

    def test_failed_final_job_write_rolls_back_checkpoint_and_revision(self) -> None:
        self.first()
        with closing(sqlite3.connect(self.path)) as database:
            database.execute("""
                CREATE TRIGGER reject_success BEFORE UPDATE OF state ON job_run
                WHEN NEW.state = 'succeeded'
                BEGIN
                    SELECT RAISE(ABORT, 'fixture final write failed');
                END
            """)
        self.now += timedelta(minutes=20)
        run = self.store.claim()
        with self.assertRaises(SourceFailure) as failure:
            self.store.commit(run, self.batch(NEXT, title="Fixture correction"))
        self.assertEqual(failure.exception.code, "storage_unavailable")
        self.store.fail(run, failure.exception)
        self.assertEqual(self.store.claim().cursor, FIRST)
        self.assertEqual(len(self.store.history(self.item_id)), 1)

    def test_backup_restores_contents_checkpoint_and_database_integrity(self) -> None:
        self.first()
        backup = self.path.with_name("test restore.sqlite3")
        with closing(sqlite3.connect(self.path)) as source, closing(sqlite3.connect(backup)) as destination:
            self.assertEqual(source.execute("PRAGMA journal_mode").fetchone()[0], "delete")
            source.backup(destination)
            self.assertEqual(destination.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        restored = SourceStore(backup, clock=lambda: self.now)
        self.assertEqual(restored.history(self.item_id), self.store.history(self.item_id))
        self.assertEqual(restored.claim().cursor, FIRST)
