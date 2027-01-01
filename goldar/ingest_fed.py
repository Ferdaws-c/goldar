"""Run the persistent Fed intake once or inspect its local source status."""

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime
from uuid import uuid4

from .fed_rss import collect_fed
from .source_policy import FED_GRANT, RequestBudget, SourceFailure, state_directory
from .source_store import SourceStore


def ingest(store: SourceStore, budget: RequestBudget) -> dict[str, object]:
    """Fetch with committed validators and publish only a successful transaction."""
    run = store.claim()
    try:
        batch = collect_fed(budget, run.cursor)
        result = store.commit(run, batch)
    except SourceFailure as error:
        store.fail(run, error)
        raise
    return {
        "source_id": FED_GRANT.source_id,
        "not_modified": batch.not_modified,
        "received_at": batch.received_at,
        "skipped": batch.skipped_count,
        **asdict(result),
    }


def main() -> int:
    """Print saved metadata counts or an explicit failure without raw content."""
    parser = argparse.ArgumentParser(description="Persist one Fed RSS batch in the local Goldar store.")
    parser.add_argument("--status", action="store_true", help="Show retained counts and checkpoint without fetching.")
    args = parser.parse_args()
    state = state_directory()
    store = SourceStore(state / "sources.sqlite3")
    try:
        output = store.status() if args.status else ingest(store, RequestBudget(state / "source-budget.sqlite3"))
    except SourceFailure as error:
        print(json.dumps({
            "code": error.code, "message": str(error), "correlation_id": uuid4().hex,
            "retriable": error.retriable, "retry_at": error.retry_at,
        }, default=datetime.isoformat), file=sys.stderr)
        return 1
    print(json.dumps(output, default=datetime.isoformat))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
