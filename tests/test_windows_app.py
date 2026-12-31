"""Smoke checks for the supported localhost entry points."""

import json
import subprocess
import sys
import unittest
from datetime import datetime, timedelta
from http import HTTPStatus
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread

from goldar import __version__
from goldar.server import LOOPBACK, GoldarServer

ROOT = Path(__file__).resolve().parents[1]


class AppTest(unittest.TestCase):
    """Exercise the running app over a real loopback socket."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = GoldarServer(0)
        cls.addClassCleanup(cls.server.server_close)
        cls.worker = Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()
        cls.addClassCleanup(cls.stop_server)

    @classmethod
    def stop_server(cls) -> None:
        """Finish serving and wait for the test server thread to stop."""
        cls.server.shutdown()
        cls.worker.join(timeout=5)
        if cls.worker.is_alive():
            raise AssertionError("The Goldar smoke-test server did not stop.")

    def request(
        self, path: str, *, method: str = "GET", host: str | None = None
    ) -> tuple[int, dict[str, str], bytes]:
        """Make an HTTP request without proxy or external network access."""
        connection = HTTPConnection(LOOPBACK, self.server.server_port, timeout=5)
        try:
            headers = {} if host is None else {"Host": host}
            connection.request(method, path, headers=headers)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_dashboard_shows_fixture_status_and_build(self) -> None:
        status, headers, body = self.request("/")
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(headers["Content-Type"], "text/html; charset=utf-8")
        self.assertIn(b"Fixture mode", body)
        self.assertIn(b'href="/health"', body)
        self.assertIn(__version__.encode(), body)
        self.assertIn((self.server.revision or "Unavailable").encode(), body)

    def test_health_reports_utc_and_current_checkout_revision(self) -> None:
        status, headers, body = self.request("/health")
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
        self.assertEqual(headers["Cache-Control"], "no-store")
        payload = json.loads(body)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["mode"], "fixture")
        self.assertEqual(payload["version"], __version__)
        if (ROOT / ".git").exists():
            revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, timeout=5)
            self.assertEqual(payload["revision"], revision.strip())
        else:
            self.assertIsNone(payload["revision"])
        start, checked = (datetime.fromisoformat(payload[key]) for key in ("started_at", "checked_at"))
        self.assertEqual(start.utcoffset(), timedelta(0))
        self.assertEqual(checked.utcoffset(), timedelta(0))
        self.assertLessEqual(start, checked)

    def test_head_has_no_body(self) -> None:
        status, headers, body = self.request("/health", method="HEAD")
        self.assertEqual(status, HTTPStatus.OK)
        self.assertGreater(int(headers["Content-Length"]), 0)
        self.assertEqual(body, b"")

    def test_unknown_route_uses_safe_error_envelope(self) -> None:
        status, _, body = self.request("/unregistered?marker=private")
        self.assertEqual(status, HTTPStatus.NOT_FOUND)
        payload = json.loads(body)
        self.assertEqual(payload["code"], "not_found")
        self.assertEqual(len(payload["correlation_id"]), 32)
        self.assertIs(payload["retriable"], False)
        self.assertNotIn(b"private", body)

    def test_external_host_is_rejected(self) -> None:
        status, _, body = self.request("/health", host="example.invalid")
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        self.assertEqual(json.loads(body)["code"], "invalid_host")

    def test_socket_is_only_bound_to_loopback(self) -> None:
        self.assertEqual(self.server.server_address[0], LOOPBACK)

    def test_startup_reports_an_occupied_port(self) -> None:
        result = subprocess.run(
            [sys.executable, "-B", "-m", "goldar", "--port", str(self.server.server_port)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=8,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("Goldar could not start", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


class StartupConfigTest(unittest.TestCase):
    """Check invalid settings via the same command used by operators."""

    def test_invalid_port_fails_with_usage(self) -> None:
        for port in ("65536", "-1", "network"):
            with self.subTest(port=port):
                result = subprocess.run(
                    [sys.executable, "-B", "-m", "goldar", "--port", port],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("--port", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
