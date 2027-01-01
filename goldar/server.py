"""Serve the local dashboard and JSON health contract."""

import json
import subprocess
from collections.abc import Mapping
from datetime import UTC, datetime
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template
from urllib.parse import parse_qs
from uuid import uuid4

from . import __version__
from .source_desk import SourceDesk
from .source_policy import SourceFailure

DEFAULT_PORT = 8765
LOOPBACK = "127.0.0.1"
MODE = "fixture"


def utc_timestamp() -> str:
    """Return an RFC 3339 timestamp in UTC."""
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def checkout_revision(root: Path) -> str | None:
    """Return the Git HEAD, or None for a source archive or inaccessible Git."""
    if not (root / ".git").exists():
        return None

    try:
        result = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    return result.stdout.strip()


class GoldarServer(ThreadingHTTPServer):
    """A loopback-only dashboard and saved-source API."""

    # Avoid Windows SO_REUSEADDR permitting competing listeners on one port.
    allow_reuse_address = False

    def __init__(self, port: int, *, desk: SourceDesk | None = None) -> None:
        package_dir = Path(__file__).resolve().parent
        self.revision = checkout_revision(package_dir.parent)
        self.started_at = utc_timestamp()
        self.desk = desk if desk is not None else SourceDesk.for_current_user()
        self.assets = {
            "/source-desk.css": ("text/css; charset=utf-8", (package_dir / "source-desk.css").read_bytes()),
            "/source-desk.js": ("text/javascript; charset=utf-8", (package_dir / "source-desk.js").read_bytes()),
        }
        template = Template((package_dir / "dashboard.html").read_text(encoding="utf-8"))
        self.dashboard = template.substitute(
            version=__version__,
            revision=escape(self.revision or "Unavailable"),
            started_at=self.started_at,
        ).encode("utf-8")
        super().__init__((LOOPBACK, port), GoldarHandler)

    def health(self) -> dict[str, str | None]:
        """Report the process health, build identity, mode, and clocks."""
        return {
            "status": "ok",
            "mode": MODE,
            "version": __version__,
            "revision": self.revision,
            "started_at": self.started_at,
            "checked_at": utc_timestamp(),
        }


class GoldarHandler(BaseHTTPRequestHandler):
    """Expose local dashboard assets, liveness and saved-source routes."""

    server: GoldarServer
    timeout = 5

    def do_GET(self) -> None:
        """Serve a dashboard or health response."""
        self.route_request()

    def do_HEAD(self) -> None:
        """Return the same headers as GET without a response body."""
        self.route_request()

    def route_request(self) -> None:
        """Validate the browser authority and dispatch an exact route."""
        port = self.server.server_port
        allowed_hosts = {f"{LOOPBACK}:{port}", f"localhost:{port}"}
        if port == 80:
            allowed_hosts.update((LOOPBACK, "localhost"))
        submitted_hosts = self.headers.get_all("Host", [])
        if len(submitted_hosts) != 1 or submitted_hosts[0].lower() not in allowed_hosts:
            self.error_response(HTTPStatus.BAD_REQUEST, "invalid_host", "Use the local Goldar URL.")
            return

        path, _, query = self.path.partition("?")
        if path == "/":
            self.respond(HTTPStatus.OK, "text/html; charset=utf-8", self.server.dashboard)
        elif path == "/health":
            self.respond_json(HTTPStatus.OK, self.server.health())
        elif path == "/sources":
            self.sources(query)
        elif path in self.server.assets:
            self.respond(HTTPStatus.OK, *self.server.assets[path])
        else:
            self.error_response(HTTPStatus.NOT_FOUND, "not_found", "This Goldar route does not exist.")

    def sources(self, query: str) -> None:
        """Serve a page of the source read model without starting intake."""
        try:
            params = parse_qs(query, keep_blank_values=True, strict_parsing=True, max_num_fields=1)
            if params and set(params) != {"cursor"}:
                raise ValueError
        except ValueError:
            self.error_response(HTTPStatus.BAD_REQUEST, "invalid_source_query", "Use at most one source cursor.")
            return

        try:
            page = self.server.desk.page(params["cursor"][0] if params else None)
        except SourceFailure as error:
            status = HTTPStatus.BAD_REQUEST if error.code == "invalid_page_cursor" else HTTPStatus.SERVICE_UNAVAILABLE
            self.error_response(status, error.code, str(error), retriable=error.retriable)
            return
        self.respond_json(HTTPStatus.OK, page)

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        """Keep the server's parser and unsupported-method errors free of request data."""
        status = HTTPStatus(code)
        self.error_response(status, "http_error", status.phrase)

    def error_response(self, status: HTTPStatus, code: str, message: str, *, retriable: bool = False) -> None:
        """Send a stable, safe error envelope."""
        self.respond_json(status, {
            "code": code,
            "message": message,
            "correlation_id": uuid4().hex,
            "retriable": retriable,
        })

    def respond_json(self, status: HTTPStatus, data: Mapping[str, object]) -> None:
        """Write UTF-8 JSON using the common response headers."""
        self.respond(status, "application/json; charset=utf-8", json.dumps(dict(data)).encode("utf-8"))

    def respond(self, status: HTTPStatus, content_type: str, body: bytes) -> None:
        """Write a bounded-length reply that the browser won't cache."""
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'",
        )
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        """Avoid retaining client-supplied request lines."""
