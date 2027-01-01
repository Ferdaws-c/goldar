"""Read saved Fed metadata and source health for the local dashboard."""

import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .fed_rss import RELEASE_URL, utc_now
from .source_policy import FED_GRANT, SourceFailure, state_directory
from .source_store import RETENTION, timestamp

PAGE_SIZE = 25
STALE_AFTER = timedelta(hours=1)
SAFE_ERRORS = {
    "intake_lease_lost", "lease_expired", "local_quota", "quota_state_unavailable",
    "source_denied", "source_timeout", "source_unavailable", "upstream_http",
    "upstream_quota", "storage_unavailable",
}
LATEST = """
    SELECT c.item_id, c.title, c.canonical_url, c.revision, c.published_at,
           c.received_at, c.available_at, coalesce(c.published_at, c.received_at) AS sort_at
    FROM content_item AS c
    WHERE c.source_id = ? AND c.received_at > ? AND c.revision = (
        SELECT max(r.revision) FROM content_item AS r WHERE r.item_id = c.item_id
    )
"""


@contextmanager
def read_database(path: Path) -> Iterator[sqlite3.Connection | None]:
    """Open an existing cache read-only and hold one SQLite snapshot."""
    try:
        path.stat()
    except FileNotFoundError:
        yield None
        return
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        yield db


def page_boundary(cursor: str | None) -> tuple[str, str] | None:
    """Validate an opaque sort boundary before using bound SQLite parameters."""
    if cursor is None:
        return None
    shape = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z~[0-9a-f]{64}"
    if re.fullmatch(shape, cursor):
        time, _, item_id = cursor.partition("~")
        try:
            datetime.fromisoformat(time)
        except ValueError:
            pass
        else:
            return time, item_id
    raise SourceFailure("invalid_page_cursor", "The source page cursor is invalid.")


class SourceDesk:
    """A read-only view of G03's SQLite data and G02's separate quota state."""

    def __init__(
        self, database: Path, budget: Path, *, clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self.database = database
        self.budget = budget
        self.clock = clock

    @classmethod
    def for_current_user(cls) -> "SourceDesk":
        """Use the same per-user files as the Windows intake command."""
        state = state_directory()
        return cls(state / "sources.sqlite3", state / "source-budget.sqlite3")

    def page(self, cursor: str | None = None) -> dict[str, object]:
        """Return one source snapshot and one keyset page of latest revisions."""
        boundary = page_boundary(cursor)
        now = self.clock().astimezone(UTC)
        cutoff = timestamp(now - RETENTION)
        checked_at = timestamp(now)
        counts = (0, 0)
        last_success = None
        attempt = None
        records = []
        try:
            with read_database(self.database) as db:
                if db is not None:
                    counts = tuple(db.execute("""
                        SELECT count(DISTINCT item_id), count(*) FROM content_item
                        WHERE source_id = ? AND received_at > ?
                    """, (FED_GRANT.source_id, cutoff)).fetchone())
                    checkpoint = db.execute("""
                        SELECT last_success_at FROM source_checkpoint
                        WHERE source_id = ? AND last_success_at > ?
                    """, (FED_GRANT.source_id, cutoff)).fetchone()
                    last_success = checkpoint[0] if checkpoint else None
                    attempt = self._last_attempt(db, cutoff, checked_at)
                    records = self._releases(db, cutoff, boundary)
            freshness = self._freshness(last_success, now)
        except (OSError, sqlite3.Error, TypeError, ValueError) as error:
            raise SourceFailure(
                "source_store_unavailable", "Saved Fed records are temporarily unavailable.",
                retriable=True,
            ) from error

        next_cursor = None
        if len(records) > PAGE_SIZE:
            records = records[:PAGE_SIZE]
            last = records[-1]
            next_cursor = f"{last['sort_at']}~{last['item_id']}"
        for record in records:
            del record["sort_at"]
        return {
            "checked_at": checked_at,
            "source": {
                "source_id": FED_GRANT.source_id,
                "publisher": "Federal Reserve Board",
                "mode": "saved_live" if counts[0] or last_success else "empty",
                "freshness": freshness,
                "last_success_at": last_success,
                "last_attempt": attempt,
                "retry": self._retry(now, attempt),
                "item_count": counts[0],
                "revision_count": counts[1],
            },
            "records": records,
            "next_cursor": next_cursor,
        }

    def _last_attempt(self, db: sqlite3.Connection, cutoff: str, now: str) -> dict[str, str | None] | None:
        row = db.execute("""
            SELECT state, started_at, lease_until, error_code FROM job_run
            WHERE source_id = ? AND started_at > ? ORDER BY started_at DESC, rowid DESC LIMIT 1
        """, (FED_GRANT.source_id, cutoff)).fetchone()
        if row is None:
            return None
        state = row["state"]
        code = row["error_code"]
        if state == "running" and row["lease_until"] <= now:
            state, code = "interrupted", "lease_expired"
        if code is not None and code not in SAFE_ERRORS:
            code = "intake_failed"
        return {"state": state, "code": code, "started_at": row["started_at"]}

    def _releases(self, db: sqlite3.Connection, cutoff: str,
                  boundary: tuple[str, str] | None) -> list[dict[str, str | int | None]]:
        query = f"SELECT * FROM ({LATEST}) AS latest"
        args: list[str | int] = [FED_GRANT.source_id, cutoff]
        if boundary:
            query += " WHERE (sort_at, item_id) < (?, ?)"
            args.extend(boundary)
        query += " ORDER BY sort_at DESC, item_id DESC LIMIT ?"
        records = [dict(row) for row in db.execute(query, (*args, PAGE_SIZE + 1))]
        if any(not RELEASE_URL.fullmatch(row["canonical_url"]) for row in records):
            raise SourceFailure("source_store_unavailable", "A saved record has an invalid Fed source link.")
        return records

    def _freshness(self, last_success: str | None, now: datetime) -> str:
        if last_success is None:
            return "unchecked"
        age = now - datetime.fromisoformat(last_success)
        if age < timedelta(0):
            return "clock_check"
        return "stale" if age >= STALE_AFTER else "fresh"

    def _retry(self, now: datetime, attempt: dict[str, str | None] | None) -> dict[str, str | None]:
        if not FED_GRANT.checked_on <= now.date() < FED_GRANT.review_on:
            return {"state": "grant_review", "next_at": None}
        if attempt and attempt["state"] == "running":
            return {"state": "running", "next_at": None}
        try:
            with read_database(self.budget) as db:
                row = db.execute("SELECT next_at FROM source_budget WHERE source_id = ?",
                                 (FED_GRANT.source_id,)).fetchone() if db is not None else None
                next_at = datetime.fromtimestamp(row[0], UTC) if row else None
        except (OSError, sqlite3.Error, TypeError, ValueError, OverflowError):
            return {"state": "unknown", "next_at": None}
        if next_at and next_at > now:
            return {"state": "cooldown", "next_at": timestamp(next_at)}
        return {"state": "ready", "next_at": None}
