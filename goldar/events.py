"""Run G05 on retained official metadata or a labeled offline demo."""

import argparse
import json
import re
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from .event_clustering import Report, cluster_reports
from .event_store import EventStore, fed_reports
from .fed_rss import utc_now
from .source_policy import SourceFailure, state_directory
from .source_store import timestamp


def load_demo() -> tuple[datetime, list[Report], dict[str, str]]:
    """Load bundled synthetic observations and their expected labels."""
    path = Path(__file__).with_name("g05-demo.json")
    fixture = json.loads(path.read_text(encoding="utf-8"))
    now = datetime.fromisoformat(fixture["as_of"])
    reports = []
    expected = {}
    for row in fixture["reports"]:
        published = datetime.fromisoformat(row["published_at"])
        available = datetime.fromisoformat(row.get("available_at", row["published_at"]))
        reports.append(Report(
            row["id"], 1, row["source"], row["origin"], row["title"],
            f"https://example.invalid/{row['id']}", published, available, available, row.get("event_ref"),
        ))
        expected[row["id"]] = row["expected"]
    return now, reports, expected


def main() -> int:
    """Output candidate events, or read the retained revisions of an event."""
    parser = argparse.ArgumentParser(description="Build local Goldar event candidates from approved Fed metadata.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="Replay labeled synthetic headlines without writing to disk.")
    mode.add_argument("--history", metavar="EVENT_ID", help="Read retained revisions for an event.")
    args = parser.parse_args()
    if args.history and not re.fullmatch(r"[0-9a-f]{64}", args.history):
        parser.error("--history requires a Goldar event ID")
    now = utc_now()
    state = state_directory()
    store = EventStore(state / "events.sqlite3")
    try:
        if args.demo:
            now, reports, _ = load_demo()
            events = cluster_reports(reports, as_of=now)
            output = {"mode": "synthetic_fixture", "as_of": timestamp(now), "input_reports": len(reports),
                      "event_count": len(events), "events": [asdict(event) for event in events]}
        elif args.history:
            output = {"mode": "saved_events", "event_id": args.history, "revisions": store.history(args.history, as_of=now)}
        else:
            reports = fed_reports(state / "sources.sqlite3", as_of=now)
            events = cluster_reports(reports, as_of=now)
            changed = store.publish(events, as_of=now)
            output = {"mode": "saved_fed_metadata", "as_of": timestamp(now), "event_count": len(events), "changed_revisions": changed,
                      "events": [asdict(event) for event in events]}
    except SourceFailure as error:
        print(json.dumps({"code": error.code, "message": str(error), "retriable": error.retriable,
                          "correlation_id": uuid4().hex}), file=sys.stderr)
        return 1
    print(json.dumps(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
