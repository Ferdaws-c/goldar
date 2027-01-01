"""Store derived event revisions with their permitted evidence references."""

import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from .event_clustering import EventCandidate, Report
from .fed_rss import RELEASE_URL
from .source_desk import read_database
from .source_policy import FED_GRANT, SourceFailure
from .source_store import RETENTION, timestamp

SCHEMA = (
    """CREATE TABLE event_revision (
        event_id TEXT NOT NULL, revision INTEGER NOT NULL, expires_at TEXT NOT NULL,
        snapshot_at TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (event_id, revision)
    )""",
    "CREATE INDEX event_expiry ON event_revision(expires_at)",
    """CREATE TABLE event_head (
        event_id TEXT PRIMARY KEY, revision INTEGER NOT NULL, digest TEXT NOT NULL, retain_until TEXT NOT NULL
    )""",
    """CREATE TABLE event_checkpoint (
        singleton INTEGER PRIMARY KEY CHECK (singleton = 1), snapshot_at TEXT NOT NULL
    )""",
)


def fed_reports(path: Path, *, as_of: datetime) -> list[Report]:
    """Read retained Fed metadata eligible at the local analysis cutoff."""
    cutoff = timestamp(as_of - RETENTION)
    current = timestamp(as_of)
    try:
        with read_database(path) as db:
            if db is None:
                return []
            rows = db.execute("""
                SELECT c.item_id, c.revision, c.source_id, c.title, c.canonical_url,
                       c.published_at, c.received_at, c.available_at, c.license_ref
                FROM content_item AS c
                WHERE c.source_id = ? AND c.received_at > ? AND c.available_at <= ?
                ORDER BY c.item_id, c.revision
            """, (FED_GRANT.source_id, cutoff, current))
            reports = []
            for row in rows:
                if row["license_ref"] != FED_GRANT.grant_id or not RELEASE_URL.fullmatch(row["canonical_url"]):
                    raise SourceFailure("event_evidence_denied", "A saved release is outside the Fed metadata grant.")
                known = datetime.fromisoformat(row["published_at"]) if row["published_at"] else None
                reports.append(Report(
                    item_id=row["item_id"], revision=row["revision"], source_id=row["source_id"],
                    origin_id="federal_reserve_board", title=row["title"], canonical_url=row["canonical_url"],
                    published_at=known, received_at=datetime.fromisoformat(row["received_at"]),
                    available_at=datetime.fromisoformat(row["available_at"]),
                ))
            return reports
    except (OSError, sqlite3.Error, TypeError, ValueError) as error:
        raise SourceFailure("event_input_unavailable", "Saved Fed evidence is unavailable.", retriable=True) from error


class EventStore:
    """A local derived store with atomic revision writes and an analysis watermark."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def publish(self, events: list[EventCandidate], *, as_of: datetime) -> int:
        """Commit changed candidates, leaving exact replays idempotent."""
        snapshot = timestamp(as_of)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path, timeout=2, isolation_level=None)) as db:
                if db.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                    raise SourceFailure("event_store_schema", "The event store requires DELETE journal mode.")
                db.execute("PRAGMA secure_delete = ON")
                db.execute("PRAGMA synchronous = FULL")
                db.execute("BEGIN IMMEDIATE")
                with db:
                    version = db.execute("PRAGMA user_version").fetchone()[0]
                    if version == 0 and not db.execute(
                        "SELECT 1 FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
                    ).fetchone():
                        for statement in SCHEMA:
                            db.execute(statement)
                        db.execute("PRAGMA user_version = 1")
                    elif version != 1:
                        raise SourceFailure("event_store_schema", "The event database schema is unsupported.")
                    previous = db.execute("SELECT snapshot_at FROM event_checkpoint").fetchone()
                    if previous and previous[0] > snapshot:
                        raise SourceFailure("stale_event_snapshot", "A newer analysis is already saved. Run again.",
                                            retriable=True)
                    db.execute("DELETE FROM event_revision WHERE expires_at <= ?", (snapshot,))
                    db.execute("DELETE FROM event_head WHERE retain_until <= ?", (snapshot,))
                    changed = self._save(db, events, snapshot)
                    db.execute("""
                        INSERT INTO event_checkpoint VALUES (1, ?)
                        ON CONFLICT(singleton) DO UPDATE SET snapshot_at = excluded.snapshot_at
                    """, (snapshot,))
                    return changed
        except (sqlite3.Error, OSError) as error:
            raise SourceFailure("event_store_unavailable", "Event revisions could not be saved.", retriable=True) from error

    def _save(self, db: sqlite3.Connection, events: list[EventCandidate], snapshot: str) -> int:
        changed = 0
        for event in events:
            if event.available_at > snapshot or event.expires_at <= snapshot:
                raise SourceFailure("event_time_window", "A candidate lies outside the analysis time window.")
            payload = json.dumps(asdict(event), sort_keys=True, separators=(",", ":"))
            digest = sha256(payload.encode()).hexdigest()
            head = db.execute("SELECT revision, digest FROM event_head WHERE event_id = ?", (event.event_id,)).fetchone()
            if head and head[1] == digest:
                continue
            revision = head[0] + 1 if head else 1
            db.execute("INSERT INTO event_revision VALUES (?, ?, ?, ?, ?)",
                       (event.event_id, revision, event.expires_at, snapshot, payload))
            db.execute("""
                INSERT INTO event_head VALUES (?, ?, ?, ?)
                ON CONFLICT(event_id) DO UPDATE SET revision = excluded.revision,
                    digest = excluded.digest, retain_until = max(retain_until, excluded.retain_until)
            """, (event.event_id, revision, digest, event.expires_at))
            changed += 1
        return changed

    def history(self, event_id: str, *, as_of: datetime) -> list[dict[str, object]]:
        """Read retained event revisions without creating or modifying the database."""
        cutoff = timestamp(as_of)
        try:
            with read_database(self.path) as db:
                if db is None:
                    return []
                rows = db.execute("""
                    SELECT revision, snapshot_at, payload FROM event_revision
                    WHERE event_id = ? AND expires_at > ? AND snapshot_at <= ? ORDER BY revision
                """, (event_id, cutoff, cutoff))
                return [
                    {**json.loads(row["payload"]), "revision": row["revision"], "snapshot_at": row["snapshot_at"]}
                    for row in rows
                ]
        except (OSError, sqlite3.Error, ValueError) as error:
            raise SourceFailure("event_store_unavailable", "Saved event revisions are unavailable.", retriable=True) from error
