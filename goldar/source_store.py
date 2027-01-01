"""Version and commit Fed metadata with its successful source checkpoint."""

import json
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from .fed_rss import RELEASE_URL, FeedBatch, FeedCursor, FeedItem, utc_now
from .source_policy import FED_GRANT, SourceFailure, require_grant

RETENTION = timedelta(days=30)
LEASE = timedelta(minutes=2)
SCHEMA = (
    """CREATE TABLE content_item (
        item_id TEXT NOT NULL, revision INTEGER NOT NULL CHECK (revision > 0),
        source_id TEXT NOT NULL, external_id TEXT NOT NULL, canonical_url TEXT NOT NULL,
        title TEXT NOT NULL, publisher_date_raw TEXT, published_at TEXT, received_at TEXT NOT NULL,
        available_at TEXT NOT NULL, content_hash TEXT NOT NULL, license_ref TEXT NOT NULL,
        PRIMARY KEY (item_id, revision)
    )""",
    "CREATE INDEX content_item_expiry ON content_item(received_at)",
    """CREATE TABLE source_checkpoint (
        source_id TEXT PRIMARY KEY, etag TEXT, last_modified TEXT, last_success_at TEXT NOT NULL
    )""",
    """CREATE TABLE job_run (
        job_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, started_at TEXT NOT NULL,
        lease_until TEXT NOT NULL, ended_at TEXT, state TEXT NOT NULL
            CHECK (state IN ('running', 'succeeded', 'failed', 'interrupted')),
        error_code TEXT
    )""",
    "CREATE UNIQUE INDEX job_run_active ON job_run(source_id) WHERE state = 'running'",
)


@dataclass(frozen=True, slots=True)
class IntakeRun:
    """A local attempt and the validator snapshot it must use."""

    job_id: str
    cursor: FeedCursor


@dataclass(frozen=True, slots=True)
class CommitCounts:
    """How a successful batch changed the local content store."""

    inserted: int
    revised: int
    duplicates: int
    expired: int


def timestamp(value: datetime) -> str:
    """Encode comparable RFC 3339 UTC timestamps with fixed precision."""
    if value.utcoffset() is None:
        raise SourceFailure("invalid_batch_time", "Source times must have a UTC offset.")
    return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def item_identity(source_id: str, url: str) -> str:
    """Derive the identity from the publisher-scoped canonical release URL."""
    return sha256(f"{source_id}\0{url}".encode()).hexdigest()


def material_hash(title: str, published_at: str | None) -> str:
    """Fingerprint the approved material fields independently of receipt and GUID."""
    return sha256(json.dumps([title, published_at], ensure_ascii=True).encode()).hexdigest()


class SourceStore:
    """The one-source SQLite store used by the Fed intake command."""

    def __init__(self, path: Path, *, clock: Callable[[], datetime] = utc_now) -> None:
        self.path = path
        self.clock = clock

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path, timeout=2, isolation_level=None)) as db:
                db.row_factory = sqlite3.Row
                if db.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                    raise SourceFailure("storage_journal", "The source store requires DELETE journal mode.")
                db.execute("PRAGMA synchronous = FULL")
                db.execute("PRAGMA secure_delete = ON")
                db.execute("BEGIN IMMEDIATE")
                with db:
                    version = db.execute("PRAGMA user_version").fetchone()[0]
                    if version == 0:
                        if db.execute("SELECT 1 FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'").fetchone():
                            raise SourceFailure("storage_schema", "The database is not a Goldar source store.")
                        for statement in SCHEMA:
                            db.execute(statement)
                        db.execute("PRAGMA user_version = 1")
                    elif version != 1:
                        raise SourceFailure("storage_schema", "The source database schema is unsupported.")
                    yield db
        except (sqlite3.Error, OSError) as error:
            raise SourceFailure(
                "storage_unavailable", "The source database could not commit the operation.",
                retriable=True,
            ) from error

    def _maintain(self, db: sqlite3.Connection, now: datetime) -> None:
        """Expire local metadata and recover leases only under the writer lock."""
        cutoff = timestamp(now - RETENTION)
        current = timestamp(now)
        db.execute("DELETE FROM content_item WHERE received_at <= ?", (cutoff,))
        db.execute("DELETE FROM source_checkpoint WHERE last_success_at <= ?", (cutoff,))
        db.execute("DELETE FROM job_run WHERE ended_at <= ?", (cutoff,))
        db.execute("""
            UPDATE job_run SET state = 'interrupted', error_code = 'lease_expired', ended_at = ?
            WHERE state = 'running' AND lease_until <= ?
        """, (current, current))

    def claim(self) -> IntakeRun:
        """Reserve one in-flight run and take a snapshot of its prior cursor."""
        with self._transaction() as db:
            now = self.clock()
            require_grant(FED_GRANT, now.astimezone(UTC))
            self._maintain(db, now)
            source = FED_GRANT.source_id
            if db.execute("SELECT 1 FROM job_run WHERE source_id = ? AND state = 'running'", (source,)).fetchone():
                raise SourceFailure("intake_busy", "A Fed intake run is already active.", retriable=True)
            cursor = db.execute("SELECT etag, last_modified FROM source_checkpoint WHERE source_id = ?", (source,)).fetchone()
            job_id = uuid4().hex
            db.execute("""
                INSERT INTO job_run (job_id, source_id, started_at, lease_until, state)
                VALUES (?, ?, ?, ?, 'running')
            """, (job_id, source, timestamp(now), timestamp(now + LEASE)))
            return IntakeRun(job_id, FeedCursor(*cursor) if cursor else FeedCursor())

    def fail(self, run: IntakeRun, error: SourceFailure) -> None:
        """Record a safe failure without changing the last committed validators."""
        with self._transaction() as db:
            db.execute("""
                UPDATE job_run SET state = 'failed', ended_at = ?, error_code = ?
                WHERE job_id = ? AND state = 'running'
            """, (timestamp(self.clock()), error.code, run.job_id))

    def commit(self, run: IntakeRun, batch: FeedBatch) -> CommitCounts:
        """Publish batch revisions, source cursor and successful job state atomically."""
        with self._transaction() as db:
            now = self.clock()
            require_grant(FED_GRANT, now.astimezone(UTC))
            committed_at = timestamp(now)
            source = FED_GRANT.source_id
            job = db.execute("""
                SELECT started_at FROM job_run
                WHERE job_id = ? AND source_id = ? AND state = 'running' AND lease_until > ?
            """, (run.job_id, source, committed_at)).fetchone()
            if job is None:
                raise SourceFailure("intake_lease_lost", "The Fed intake lease is no longer active.", retriable=True)
            received = timestamp(batch.received_at)
            if not job["started_at"] <= received <= committed_at:
                raise SourceFailure("invalid_batch_time", "The batch receipt time is outside the active intake run.")
            batch.cursor.headers()
            if batch.not_modified and (batch.items or run.cursor == FeedCursor() or batch.cursor != run.cursor):
                raise SourceFailure("invalid_batch", "A not-modified result must preserve the committed cursor.")

            self._maintain(db, now)
            counts = self._write_items(db, batch, received, committed_at, timestamp(now - RETENTION))
            db.execute("""
                INSERT INTO source_checkpoint VALUES (?, ?, ?, ?)
                ON CONFLICT (source_id) DO UPDATE SET
                    etag = excluded.etag, last_modified = excluded.last_modified,
                    last_success_at = excluded.last_success_at
            """, (source, batch.cursor.etag, batch.cursor.last_modified, received))
            db.execute("""
                UPDATE job_run SET state = 'succeeded', ended_at = ? WHERE job_id = ?
            """, (committed_at, run.job_id))
            return counts

    def _write_items(
        self, db: sqlite3.Connection, batch: FeedBatch, received: str, available: str, cutoff: str,
    ) -> CommitCounts:
        inserted = revised = duplicates = expired = 0
        seen: dict[str, str] = {}
        for item in batch.items:
            identity, published, digest = self._item_metadata(item, received)
            if identity in seen:
                if seen[identity] != digest:
                    raise SourceFailure("conflicting_batch", "One response contained conflicting versions of a Fed release.")
                duplicates += 1
                continue
            seen[identity] = digest
            # The feed can still list old releases after local retention expires.
            if published is not None and published <= cutoff:
                expired += 1
                continue
            latest = db.execute("""
                SELECT revision, content_hash FROM content_item
                WHERE item_id = ? ORDER BY revision DESC LIMIT 1
            """, (identity,)).fetchone()
            if latest is not None and latest["content_hash"] == digest:
                duplicates += 1
                continue
            revision = 1 if latest is None else latest["revision"] + 1
            db.execute("""
                INSERT INTO content_item (
                    item_id, revision, source_id, external_id, canonical_url, title,
                    publisher_date_raw, published_at, received_at, available_at, content_hash, license_ref
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                identity, revision, item.source_id, item.external_id, item.canonical_url,
                item.title, item.publisher_date_raw, published, received, available, digest, item.license_ref,
            ))
            inserted += latest is None
            revised += latest is not None
        return CommitCounts(inserted, revised, duplicates, expired)

    def _item_metadata(self, item: FeedItem, received: str) -> tuple[str, str | None, str]:
        if (
            item.source_id != FED_GRANT.source_id or item.license_ref != FED_GRANT.grant_id
            or not RELEASE_URL.fullmatch(item.canonical_url) or not 0 < len(item.title) <= 512
            or not 0 < len(item.external_id) <= 512
            or (item.publisher_date_raw is not None and len(item.publisher_date_raw) > 128)
            or timestamp(item.received_at) != received
        ):
            raise SourceFailure("invalid_item", "The batch contains metadata outside the Fed source contract.")
        published = None if item.published_at is None else timestamp(item.published_at)
        return item_identity(item.source_id, item.canonical_url), published, material_hash(item.title, published)

    def status(self) -> dict[str, str | int | None]:
        """Return aggregate source status without contacting the network."""
        with self._transaction() as db:
            self._maintain(db, self.clock())
            counts = db.execute("SELECT count(DISTINCT item_id), count(*) FROM content_item").fetchone()
            success = db.execute("SELECT last_success_at FROM source_checkpoint").fetchone()
            last = db.execute("SELECT state, error_code FROM job_run ORDER BY started_at DESC, rowid DESC LIMIT 1").fetchone()
            return {
                "source_id": FED_GRANT.source_id,
                "items": counts[0], "revisions": counts[1],
                "last_success_at": success[0] if success else None,
                "last_attempt_state": last[0] if last else None,
                "last_error_code": last[1] if last else None,
            }

    def history(self, item_id: str) -> list[dict[str, str | int | None]]:
        """Return retained revisions of one source item in revision order."""
        with self._transaction() as db:
            self._maintain(db, self.clock())
            return [dict(row) for row in db.execute(
                "SELECT * FROM content_item WHERE item_id = ? ORDER BY revision", (item_id,),
            )]
