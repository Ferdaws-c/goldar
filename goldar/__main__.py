"""Run the Goldar fixture dashboard from a local checkout."""

import argparse
import sys

from .server import DEFAULT_PORT, LOOPBACK, GoldarServer


def main() -> int:
    """Validate the runtime and listen until the operator stops the app."""
    parser = argparse.ArgumentParser(description="Run the local Goldar fixture dashboard.")
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"localhost port (default: {DEFAULT_PORT}, 0 selects a free port)",
    )
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    if sys.version_info[:2] != (3, 13):
        parser.error("Goldar requires Python 3.13")

    try:
        server = GoldarServer(args.port)
    except OSError as error:
        print(f"Goldar could not start on {LOOPBACK}:{args.port}: {error}", file=sys.stderr)
        return 1

    with server:
        print(f"Goldar fixture mode: http://{LOOPBACK}:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Goldar stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
