"""Launch the local Chessopedia Stage 0 shell."""

from __future__ import annotations

import argparse
import sys

from chessopedia.server import serve


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chessopedia Stage 0 local shell")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open a browser. The local server never opens one automatically.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    httpd = serve(args.host, args.port)
    url = f"http://{args.host}:{args.port}/"
    print(f"Chessopedia Stage 0 is running at {url}", flush=True)
    print("Offline local server. Press Ctrl+C to stop.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
