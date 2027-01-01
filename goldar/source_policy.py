"""The approved Fed source and its local request budget."""

import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path


def state_directory() -> Path:
    """Resolve the per-user local application state directory."""
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state") / "Goldar"


@dataclass(frozen=True, slots=True)
class SourceGrant:
    """Project approval for one HTTPS feed and a restricted metadata intake."""

    source_id: str
    grant_id: str
    host: str
    path: str
    terms_url: str
    approved_by: str
    checked_on: date
    review_on: date
    minimum_interval: int


FED_GRANT = SourceGrant(
    source_id="fed_monetary_policy",
    grant_id="DS-01-G02-2027-01-01",
    host="www.federalreserve.gov",
    path="/feeds/press_monetary.xml",
    terms_url="https://www.federalreserve.gov/disclaimer.htm",
    approved_by="Ferdaws",
    checked_on=date(2027, 1, 1),
    review_on=date(2027, 4, 1),
    minimum_interval=15 * 60,
)


class SourceFailure(Exception):
    """A safe, typed collection failure with optional retry timing."""

    def __init__(self, code: str, message: str, *, retriable: bool = False,
                 retry_at: datetime | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.retriable = retriable
        self.retry_at = retry_at


def require_grant(grant: SourceGrant, now: datetime) -> None:
    """Fail closed before opening a socket for an unknown or expired grant."""
    if grant != FED_GRANT or not grant.checked_on <= now.date() < grant.review_on:
        raise SourceFailure("source_denied", "The Fed RSS source grant is unavailable or expired.")


class RequestBudget:
    """Share a durable attempt gate across local instances of the collector."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def reserve(self, grant: SourceGrant, now: datetime) -> None:
        """Charge an attempt before network I/O, even if the fetch later fails."""
        self._update(grant.source_id, now.timestamp() + grant.minimum_interval, now.timestamp())

    def defer(self, grant: SourceGrant, until: datetime) -> None:
        """Honor a server delay without shortening the existing cooldown."""
        self._update(grant.source_id, until.timestamp(), None)

    def _update(self, source_id: str, next_at: float, now: float | None) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path, timeout=2, isolation_level=None)) as db:
                db.execute("""
                    CREATE TABLE IF NOT EXISTS source_budget (
                        source_id TEXT PRIMARY KEY,
                        next_at REAL NOT NULL
                    )
                """)
                # Starting the write transaction before reading makes this reservation atomic.
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT next_at FROM source_budget WHERE source_id = ?", (source_id,)).fetchone()
                if now is not None and row is not None and row[0] > now:
                    raise SourceFailure(
                        "local_quota", "The source request is in its cooldown window.", retriable=True,
                        retry_at=datetime.fromtimestamp(row[0], UTC),
                    )
                db.execute("""
                    INSERT INTO source_budget VALUES (?, ?)
                    ON CONFLICT(source_id) DO UPDATE SET next_at = max(next_at, excluded.next_at)
                """, (source_id, next_at))
                db.commit()
        except (OSError, sqlite3.Error) as error:
            raise SourceFailure(
                "quota_state_unavailable", "The local source request budget is unavailable.", retriable=True,
            ) from error
