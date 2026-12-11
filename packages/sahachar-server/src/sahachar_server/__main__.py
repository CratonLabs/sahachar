"""`python -m sahachar_server migrate` brings the database up to date;
`python -m sahachar_server serve` runs the API. Both read SAHACHAR_DATABASE_URL."""

import argparse
import os
import sys
from collections.abc import Sequence

import uvicorn

from sahachar_server.app import create_app
from sahachar_store import connect, migrate


def parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m sahachar_server")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="bring the database to the latest migration")
    serve = commands.add_parser("serve", help="run the HTTP API")
    # This machine only, until sign-in exists (defaults-taken 21).
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    options = parse(sys.argv[1:] if argv is None else argv)
    if options.command == "migrate":
        url = os.environ.get("SAHACHAR_DATABASE_URL", "")
        if not url:
            print("SAHACHAR_DATABASE_URL is not set", file=sys.stderr)
            return 2
        engine = connect(url)
        migrate(engine)
        engine.dispose()
        return 0
    uvicorn.run(create_app(), host=options.host, port=options.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
