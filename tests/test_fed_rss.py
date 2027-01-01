"""Offline regression tests for G02's feed and source boundaries."""

import io
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from http.client import HTTPResponse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from goldar import fed_rss
from goldar.fed_rss import FeedCursor, collect_fed
from goldar.source_policy import FED_GRANT, RequestBudget, SourceFailure

NOW = datetime(2027, 1, 2, 12, tzinfo=UTC)
RSS = b'''<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel>
<item><title>Fixture policy release</title>
<link>https://www.federalreserve.gov/newsevents/pressreleases/monetary20270101a.htm</link>
<guid>fixture-one</guid><pubDate>Fri, 1 Jan 2027 14:00:00 -0500</pubDate>
<description>Excluded body marker</description></item>
<item><title>Third-party fixture</title><link>https://example.invalid/report</link>
<guid>fixture-two</guid></item>
</channel></rss>'''


class MemorySocket:
    """Expose an in-memory HTTP exchange to the real stdlib parser."""

    def __init__(self, wire: bytes) -> None:
        self.wire = wire

    def makefile(self, mode: str) -> io.BytesIO:
        """Give the HTTP parser a stream of the supplied bytes."""
        return io.BytesIO(self.wire)


def response(body: bytes = RSS, status: int = 200, extra: bytes = b"",
             media_type: bytes = b"application/rss+xml") -> HTTPResponse:
    """Build a deterministic HTTP response with deliberately synthetic RSS."""
    wire = (f"HTTP/1.1 {status} Fixture\r\n".encode() +
            b"Content-Type: " + media_type + b"\r\n" + extra + b"\r\n" + body)
    reply = HTTPResponse(MemorySocket(wire))
    reply.begin()
    return reply


class FeedTest(unittest.TestCase):
    """Exercise live connector logic with an offline HTTP transport."""

    def setUp(self) -> None:
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "quota.sqlite3"
        self.budget = RequestBudget(self.path)
        now = patch("goldar.fed_rss.utc_now", return_value=NOW)
        self.clock = now.start()
        self.addCleanup(now.stop)
        transport = patch("goldar.fed_rss.HTTPSConnection")
        self.transport = transport.start()
        self.addCleanup(transport.stop)

    def test_metadata_only_and_explicit_utc(self) -> None:
        conn = self.transport.return_value
        conn.getresponse.return_value = response(b"\xef\xbb\xbf" + RSS, extra=b'ETag: "fixture"\r\n')
        batch = collect_fed(self.budget)
        conn.request.assert_called_once()
        self.assertEqual(conn.request.call_args.args, ("GET", FED_GRANT.path))
        self.transport.assert_called_once_with(FED_GRANT.host, timeout=15)
        self.assertEqual(batch.skipped_count, 1)
        item, = batch.items
        self.assertEqual(item.external_id, "fixture-one")
        self.assertEqual(item.license_ref, FED_GRANT.grant_id)
        self.assertEqual(item.published_at, datetime(2027, 1, 1, 19, tzinfo=UTC))
        self.assertEqual(item.received_at, NOW)
        self.assertNotIn("Excluded body marker", json.dumps(asdict(item), default=str))
        self.assertEqual(batch.cursor.etag, '"fixture"')

    def test_denied_or_expired_grant_never_calls_transport(self) -> None:
        with self.assertRaisesRegex(SourceFailure, "grant"):
            collect_fed(self.budget, grant=replace(FED_GRANT, host="example.invalid"))
        self.clock.return_value = datetime(2027, 4, 1, tzinfo=UTC)
        with self.assertRaisesRegex(SourceFailure, "grant"):
            collect_fed(self.budget)
        self.transport.assert_not_called()
        self.assertFalse(self.path.exists())

    def test_redirect_is_never_followed_and_charges_attempt(self) -> None:
        conn = self.transport.return_value
        conn.getresponse.return_value = response(b"", 302, b"Location: https://example.invalid/\r\n")
        with self.assertRaises(SourceFailure) as result:
            collect_fed(self.budget)
        self.assertEqual(result.exception.code, "unexpected_redirect")
        with self.assertRaises(SourceFailure) as again:
            collect_fed(RequestBudget(self.path))
        self.assertEqual(again.exception.code, "local_quota")
        conn.request.assert_called_once()

    def test_rate_limit_persists_retry_after(self) -> None:
        self.transport.return_value.getresponse.return_value = response(b"", 429, b"Retry-After: 1800\r\n")
        with self.assertRaises(SourceFailure) as result:
            collect_fed(self.budget)
        self.assertEqual(result.exception.code, "upstream_quota")
        self.assertEqual(result.exception.retry_at, NOW + timedelta(minutes=30))
        self.clock.return_value += timedelta(minutes=16)
        with self.assertRaises(SourceFailure) as during_backoff:
            collect_fed(RequestBudget(self.path))
        self.assertEqual(during_backoff.exception.retry_at, result.exception.retry_at)
        self.transport.assert_called_once()

    def test_not_modified_produces_no_items(self) -> None:
        conn = self.transport.return_value
        conn.getresponse.return_value = response(b"", 304)
        cursor = FeedCursor(etag='"cached"')
        batch = collect_fed(self.budget, cursor)
        self.assertEqual(conn.request.call_args.kwargs["headers"]["If-None-Match"], '"cached"')
        self.assertTrue(batch.not_modified)
        self.assertEqual(batch.cursor, cursor)
        self.assertEqual(batch.items, ())

    def test_rejects_malformed_and_dtd_xml(self) -> None:
        for body, code in ((b"<rss>", "invalid_rss"), (b"<!DOCTYPE rss><rss/>", "unsafe_xml")):
            with self.subTest(code=code), self.assertRaises(SourceFailure) as result:
                fed_rss.parse_feed(body, FED_GRANT, NOW)
            self.assertEqual(result.exception.code, code)

    def test_missing_date_stays_unknown(self) -> None:
        no_date = RSS.replace(b"Fri, 1 Jan 2027 14:00:00 -0500", b"later")
        items, _ = fed_rss.parse_feed(no_date, FED_GRANT, NOW)
        self.assertEqual(items[0].publisher_date_raw, "later")
        self.assertIsNone(items[0].published_at)

    def test_streaming_limit_without_content_length(self) -> None:
        self.transport.return_value.getresponse.return_value = response(b"x" * (fed_rss.MAX_BYTES + 1))
        with self.assertRaises(SourceFailure) as result:
            collect_fed(self.budget)
        self.assertEqual(result.exception.code, "payload_too_large")

    def test_non_xml_is_rejected(self) -> None:
        self.transport.return_value.getresponse.return_value = response(media_type=b"text/html")
        with self.assertRaises(SourceFailure) as result:
            collect_fed(self.budget)
        self.assertEqual(result.exception.code, "invalid_content_type")

    def test_transport_timeout_is_safe_and_retryable(self) -> None:
        self.transport.return_value.request.side_effect = TimeoutError("fixture detail")
        with self.assertRaises(SourceFailure) as result:
            collect_fed(self.budget)
        self.assertEqual(result.exception.code, "source_timeout")
        self.assertTrue(result.exception.retriable)
        self.assertNotIn("fixture detail", str(result.exception))

    def test_concurrent_attempts_reserve_once(self) -> None:
        def reserve() -> str:
            try:
                RequestBudget(self.path).reserve(FED_GRANT, NOW)
                return "charged"
            except SourceFailure as error:
                return error.code

        with ThreadPoolExecutor(max_workers=4) as workers:
            checks = list(workers.map(lambda _: reserve(), range(4)))
        self.assertCountEqual(checks, ["charged", "local_quota", "local_quota", "local_quota"])
