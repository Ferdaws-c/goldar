"""Exercise the saved-source API against real temporary SQLite files."""

import json
import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlencode

from goldar.fed_rss import FeedBatch, FeedCursor, FeedItem
from goldar.server import LOOPBACK, GoldarServer
from goldar.source_desk import PAGE_SIZE, STALE_AFTER, SourceDesk
from goldar.source_policy import FED_GRANT, RequestBudget, SourceFailure
from goldar.source_store import RETENTION, SourceStore

START = datetime(2027, 1, 2, 12, tzinfo=UTC)


class DeskTest(unittest.TestCase):
    """Check the same read-only routes used by the browser."""

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.database = Path(temporary.name) / "Fed records.sqlite3"
        self.budget = Path(temporary.name) / "Fed quota.sqlite3"
        self.now = START
        self.store = SourceStore(self.database, clock=lambda: self.now)
        self.server = GoldarServer(0, desk=SourceDesk(self.database, self.budget, clock=lambda: self.now))
        self.addCleanup(self.server.server_close)
        worker = Thread(target=self.server.serve_forever, kwargs={"poll_interval": .05}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 4)
        self.addCleanup(self.server.shutdown)

    def request(self, path: str, *, method: str = "GET") -> tuple[int, dict[str, str], bytes]:
        """Request a path through the loopback HTTP server."""
        with closing(HTTPConnection(LOOPBACK, self.server.server_port, timeout=4)) as client:
            client.request(method, path)
            response = client.getresponse()
            return response.status, dict(response.getheaders()), response.read()

    def page(self, path: str = "/sources") -> dict:
        """Read a successful source response."""
        status, headers, body = self.request(path)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        return json.loads(body)

    def records(self, count: int = 1) -> tuple[FeedItem, ...]:
        """Generate approved-shape synthetic Fed rows in the retention window."""
        return tuple(
            FeedItem(
                FED_GRANT.source_id, FED_GRANT.grant_id, f"fixture-guid-{i}",
                "https://www.federalreserve.gov/newsevents/pressreleases/"
                f"monetary202701{1 + i // 26:02}{chr(97 + i % 26)}.htm",
                f"Fixture release {i}", None, START - timedelta(hours=5), self.now,
            ) for i in range(count)
        )

    def save(self, items: tuple[FeedItem, ...]) -> None:
        """Send a synthetic batch through the normal G03 write entry point."""
        self.store.commit(
            self.store.claim(), FeedBatch(items, 0, FeedCursor('"fixture"'), False, self.now),
        )

    def test_empty_endpoint_creates_no_database_or_quota_file(self) -> None:
        result = self.page()
        self.assertEqual(result["records"], [])
        self.assertIsNone(result["next_cursor"])
        self.assertEqual(result["source"]["mode"], "empty")
        self.assertEqual(result["source"]["freshness"], "unchecked")
        self.assertIsNone(result["source"]["last_attempt"])
        self.assertFalse(self.database.exists())
        self.assertFalse(self.budget.exists())

    def test_saved_live_metadata_shows_one_latest_release_after_repeat_and_correction(self) -> None:
        original, = self.records()
        self.save((original,))
        self.now += timedelta(minutes=15)
        self.save((replace(original, received_at=self.now),))
        self.now += timedelta(minutes=15)
        self.save((replace(original, title="Corrected fixture release", received_at=self.now),))
        result = self.page()
        item, = result["records"]
        self.assertEqual(item["canonical_url"], original.canonical_url)
        self.assertEqual(item["title"], "Corrected fixture release")
        self.assertEqual(item["revision"], 2)
        self.assertEqual(item["published_at"], "2027-01-02T07:00:00.000000Z")
        self.assertEqual(item["received_at"], "2027-01-02T12:30:00.000000Z")
        self.assertNotIn("external_id", item)
        self.assertEqual(result["source"]["publisher"], "Federal Reserve Board")
        self.assertEqual(result["source"]["mode"], "saved_live")
        self.assertEqual(result["source"]["item_count"], 1)
        self.assertEqual(result["source"]["revision_count"], 2)
        self.assertEqual(result["source"]["freshness"], "fresh")

    def test_staleness_failure_and_cooldown_preserve_last_success(self) -> None:
        self.save(self.records())
        self.now += STALE_AFTER
        run = self.store.claim()
        RequestBudget(self.budget).reserve(FED_GRANT, self.now)
        self.store.fail(run, SourceFailure("source_timeout", "Synthetic timeout."))
        result = self.page()
        source = result["source"]
        self.assertEqual(source["freshness"], "stale")
        self.assertEqual(source["last_success_at"], "2027-01-02T12:00:00.000000Z")
        self.assertEqual(source["last_attempt"]["code"], "source_timeout")
        self.assertEqual(source["last_attempt"]["state"], "failed")
        self.assertEqual(source["retry"], {"state": "cooldown", "next_at": "2027-01-02T13:15:00.000000Z"})
        self.assertEqual(len(result["records"]), 1)

    def test_expired_lease_is_displayed_without_mutating_store(self) -> None:
        self.store.claim()
        self.now += timedelta(minutes=3)
        self.assertEqual(self.page()["source"]["last_attempt"]["state"], "interrupted")
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT state FROM job_run").fetchone()[0], "running")

    def test_keyset_pages_have_no_repeated_or_missing_release(self) -> None:
        self.save(self.records(PAGE_SIZE + 3))
        first = self.page()
        self.assertEqual(len(first["records"]), PAGE_SIZE)
        second = self.page("/sources?" + urlencode({"cursor": first["next_cursor"]}))
        self.assertEqual(len(second["records"]), 3)
        keys = {item["item_id"] for item in first["records"] + second["records"]}
        self.assertEqual(len(keys), PAGE_SIZE + 3)
        self.assertIsNone(second["next_cursor"])

    def test_expired_data_is_hidden_without_deleting_from_get(self) -> None:
        self.save(self.records())
        self.now += RETENTION
        page = self.page()
        self.assertEqual(page["source"]["mode"], "empty")
        self.assertEqual(page["records"], [])
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM content_item").fetchone()[0], 1)

    def test_invalid_cursor_and_query_return_safe_errors(self) -> None:
        for query, expected in (
            ("cursor=not-a-cursor", "invalid_page_cursor"),
            ("cursor=1&cursor=2", "invalid_source_query"),
            ("unknown=1", "invalid_source_query"),
        ):
            with self.subTest(query=query):
                status, _, body = self.request("/sources?" + query)
                self.assertEqual(status, 400)
                self.assertEqual(json.loads(body)["code"], expected)

    def test_unreadable_store_is_distinct_from_app_liveness(self) -> None:
        self.database.write_bytes(b"private test content")
        status, _, body = self.request("/sources")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["code"], "source_store_unavailable")
        self.assertNotIn(b"private test content", body)
        self.assertEqual(json.loads(self.request("/health")[2])["status"], "ok")

    def test_local_assets_and_content_security_policy(self) -> None:
        status, headers, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b'/source-desk.js', body)
        self.assertIn("connect-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(self.request("/source-desk.css")[1]["Content-Type"], "text/css; charset=utf-8")
        self.assertEqual(self.request("/source-desk.js")[1]["Content-Type"], "text/javascript; charset=utf-8")
