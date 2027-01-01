"""Collect approved metadata from the Fed's Monetary Policy RSS feed."""

import argparse
import json
import os
import re
import sys
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from http.client import HTTPException, HTTPSConnection, HTTPResponse
from pathlib import Path
from time import monotonic
from uuid import uuid4
from xml.etree import ElementTree
from xml.parsers import expat

from .source_policy import FED_GRANT, RequestBudget, SourceFailure, SourceGrant, require_grant

MAX_BYTES = 512 * 1024
TIMEOUT_SECONDS = 15
RELEASE_URL = re.compile(
    r"https://www\.federalreserve\.gov/newsevents/pressreleases/monetary[0-9]{8}[a-z]\.htm"
)


@dataclass(frozen=True, slots=True)
class FeedCursor:
    """HTTP validators that a caller may commit after accepting the batch."""

    etag: str | None = None
    last_modified: str | None = None

    def headers(self) -> dict[str, str]:
        """Build an allowlisted set of conditional request headers."""
        headers = {}
        for name, value in (("If-None-Match", self.etag), ("If-Modified-Since", self.last_modified)):
            if value is None:
                continue
            if not re.fullmatch(r"[\x20-\x7e]{1,512}", value):
                raise SourceFailure("invalid_cursor", "A feed validator has an invalid format.")
            headers[name] = value
        return headers


@dataclass(frozen=True, slots=True)
class FeedItem:
    """Per-item provenance and allowed fields, ready for G03 normalization."""

    source_id: str
    license_ref: str
    external_id: str
    canonical_url: str
    title: str
    publisher_date_raw: str | None
    published_at: datetime | None
    received_at: datetime


@dataclass(frozen=True, slots=True)
class FeedBatch:
    """One successful intake attempt and its candidate transport cursor."""

    items: tuple[FeedItem, ...]
    skipped_count: int
    cursor: FeedCursor
    not_modified: bool
    received_at: datetime


def utc_now() -> datetime:
    """Return the current UTC wall clock for this collector."""
    return datetime.now(UTC)


def publisher_date(text: str | None) -> datetime | None:
    """Parse an RSS or HTTP date with an explicit offset, preserving unknowns."""
    if not text:
        return None
    try:
        parsed = parsedate_to_datetime(text)
        return parsed.astimezone(UTC) if parsed.utcoffset() is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def retry_time(value: str | None, now: datetime) -> datetime | None:
    """Read either Retry-After format using the time the response was received."""
    if value is None:
        return None
    value = value.strip()
    if re.fullmatch(r"[0-9]{1,10}", value):
        return now + timedelta(seconds=int(value))
    return publisher_date(value)


def xml_tree(body: bytes) -> ElementTree.Element:
    """Parse original XML bytes, refusing DTDs before expanding entities."""
    tree = ElementTree.TreeBuilder()
    parser = expat.ParserCreate()
    parser.StartElementHandler = tree.start
    parser.EndElementHandler = tree.end
    parser.CharacterDataHandler = tree.data

    def reject_dtd(*_args: object) -> None:
        raise SourceFailure("unsafe_xml", "The RSS response contains a prohibited XML declaration.")

    parser.StartDoctypeDeclHandler = reject_dtd
    parser.ExternalEntityRefHandler = reject_dtd
    try:
        parser.Parse(body, True)
        return tree.close()
    except (expat.ExpatError, ElementTree.ParseError, LookupError, ValueError) as error:
        raise SourceFailure("invalid_rss", "The source did not return well-formed RSS.") from error


def parse_feed(body: bytes, grant: SourceGrant, received_at: datetime) -> tuple[tuple[FeedItem, ...], int]:
    """Admit only first-party release links and bounded approved fields."""
    root = xml_tree(body)
    channel = root.find("channel") if root.tag == "rss" else None
    if channel is None:
        raise SourceFailure("invalid_rss", "The response does not contain an RSS channel.")

    items = []
    skipped = 0
    for entry in channel.findall("item"):
        link = entry.findtext("link", "").strip()
        title = " ".join(entry.findtext("title", "").split())
        guid = entry.findtext("guid", "").strip()
        if not RELEASE_URL.fullmatch(link) or not 0 < len(title) <= 512 or not 0 < len(guid) <= 512:
            skipped += 1
            continue
        date_field = entry.findtext("pubDate", "").strip()
        raw_date = date_field if 0 < len(date_field) <= 128 else None
        items.append(FeedItem(
            source_id=grant.source_id,
            license_ref=grant.grant_id,
            external_id=guid,
            canonical_url=link,
            title=title,
            publisher_date_raw=raw_date,
            published_at=publisher_date(raw_date),
            received_at=received_at,
        ))
    if skipped and not items:
        raise SourceFailure("no_admissible_items", "The RSS response contained no admissible release metadata.")
    return tuple(items), skipped


def read_body(response: HTTPResponse, deadline: float) -> bytes:
    """Read the decoded HTTP transfer within the source payload budget."""
    media_type = response.headers.get_content_type()
    if media_type not in {"text/xml", "application/xml", "application/rss+xml"}:
        raise SourceFailure("invalid_content_type", "The source returned an unexpected content type.")
    if response.getheader("Content-Encoding", "identity").lower() != "identity":
        raise SourceFailure("unsupported_encoding", "The source returned an unsupported content encoding.")
    if response.length is not None and response.length > MAX_BYTES:
        raise SourceFailure("payload_too_large", "The RSS response exceeds the 512 KiB limit.")
    body = bytearray()
    while len(body) <= MAX_BYTES:
        if monotonic() >= deadline:
            raise TimeoutError
        block = response.read1(min(65536, MAX_BYTES + 1 - len(body)))
        if not block:
            if response.length:
                raise SourceFailure("incomplete_response", "The RSS response ended early.", retriable=True)
            return bytes(body)
        body.extend(block)
    raise SourceFailure("payload_too_large", "The RSS response exceeds the 512 KiB limit.")


def collect_fed(
    budget: RequestBudget, cursor: FeedCursor = FeedCursor(), *, grant: SourceGrant = FED_GRANT,
) -> FeedBatch:
    """Fetch once, with no redirect, and return metadata plus candidate validators."""
    now = utc_now()
    require_grant(grant, now)
    conditional_headers = cursor.headers()
    budget.reserve(grant, now)
    deadline = monotonic() + TIMEOUT_SECONDS
    try:
        with closing(HTTPSConnection(grant.host, timeout=TIMEOUT_SECONDS)) as connection:
            connection.request("GET", grant.path, headers={
                "Accept": "application/rss+xml, application/xml, text/xml",
                "Accept-Encoding": "identity",
                "User-Agent": "Goldar-Fed-RSS/0.1",
                **conditional_headers,
            })
            with connection.getresponse() as response:
                return read_batch(response, deadline, grant, cursor, budget)
    except TimeoutError as error:
        raise SourceFailure("source_timeout", "The Fed RSS request timed out.", retriable=True) from error
    except (OSError, HTTPException) as error:
        raise SourceFailure("source_unavailable", "The Fed RSS request failed.", retriable=True) from error


def read_batch(response: HTTPResponse, deadline: float, grant: SourceGrant,
               cursor: FeedCursor, budget: RequestBudget) -> FeedBatch:
    """Map response statuses and enforce upstream backoff."""
    if response.status == 304:
        if cursor == FeedCursor():
            raise SourceFailure("unexpected_not_modified", "The feed returned 304 without a conditional request.")
        return FeedBatch((), 0, cursor, True, utc_now())
    if 300 <= response.status < 400:
        raise SourceFailure("unexpected_redirect", "The Fed RSS response requested an unsupported redirect.")
    if response.status in {429, 503}:
        now = utc_now()
        until = retry_time(response.getheader("Retry-After"), now)
        fallback = now + timedelta(seconds=grant.minimum_interval)
        until = max(until or fallback, fallback)
        budget.defer(grant, until)
        code = "upstream_quota" if response.status == 429 else "source_unavailable"
        raise SourceFailure(code, "The Fed RSS service asked the collector to back off.",
                            retriable=True, retry_at=until)
    if response.status != 200:
        raise SourceFailure("upstream_http", "The Fed RSS service returned an unsuccessful status.",
                            retriable=500 <= response.status < 600)

    body = read_body(response, deadline)
    received_at = utc_now()
    items, skipped = parse_feed(body, grant, received_at)
    new_cursor = FeedCursor(response.getheader("ETag"), response.getheader("Last-Modified"))
    new_cursor.headers()
    return FeedBatch(items, skipped, new_cursor, False, received_at)


def main() -> int:
    """Make one authorized local intake attempt and print a safe result."""
    parser = argparse.ArgumentParser(description="Read the official Fed monetary-policy RSS feed once.")
    parser.add_argument("--show-items", action="store_true", help="Print the approved metadata for local review.")
    args = parser.parse_args()
    state_dir = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state") / "Goldar"
    try:
        batch = collect_fed(RequestBudget(state_dir / "source-budget.sqlite3"))
    except SourceFailure as error:
        print(json.dumps({
            "code": error.code, "message": str(error), "correlation_id": uuid4().hex,
            "retriable": error.retriable, "retry_at": error.retry_at,
        }, default=datetime.isoformat), file=sys.stderr)
        return 1

    output: dict[str, object] = {
        "source_id": FED_GRANT.source_id, "publisher": "Federal Reserve Board", "mode": "live",
        "item_count": len(batch.items), "skipped_count": batch.skipped_count, "received_at": batch.received_at,
    }
    if args.show_items:
        output["items"] = [asdict(item) for item in batch.items]
    print(json.dumps(output, default=datetime.isoformat))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
