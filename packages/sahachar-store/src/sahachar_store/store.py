"""The case store: save appends a case's new events; load replays them."""

from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config

from sahachar.case import Case
from sahachar_store.codec import decode, encode
from sahachar_store.schema import SCHEMA, case_events

MIGRATIONS = Path(__file__).parent / "migrations"


class CaseNotFound(LookupError):
    """No event has ever been stored for this case."""


class StaleCase(RuntimeError):
    """Someone else stored events for this case since it was loaded. Load it again and
    redo the change."""


def connect(url: str) -> sa.Engine:
    """An engine for a Postgres URL, on the psycopg 3 driver whatever the URL names."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url[len(prefix) :]
    return sa.create_engine(url, pool_pre_ping=True)


def migrate(engine: sa.Engine) -> None:
    """Bring the database to the latest migration. Safe to run any number of times."""
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.begin() as connection:
        connection.execute(sa.text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


class CaseStore:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    def save(self, case: Case) -> None:
        """Append the case's events not yet stored, in one transaction. Raises
        `StaleCase` if another writer appended to the case first; nothing is written."""
        pending = case.uncommitted()
        if not pending:
            return
        rows = []
        for offset, event in enumerate(pending, start=1):
            kind, payload = encode(event)
            rows.append(
                {
                    "case_id": case.id,
                    "seq": case.committed + offset,
                    "kind": kind,
                    "payload": payload,
                }
            )
        try:
            with self._engine.begin() as connection:
                connection.execute(case_events.insert(), rows)
        except sa.exc.IntegrityError as error:
            raise StaleCase(f"case {case.id!r} changed since it was loaded") from error
        case.mark_committed()

    def load(self, case_id: str) -> Case:
        """The case, rebuilt by replaying its events through the engine's checks."""
        with self._engine.connect() as connection:
            rows = connection.execute(
                sa.select(case_events.c.kind, case_events.c.payload)
                .where(case_events.c.case_id == case_id)
                .order_by(case_events.c.seq)
            ).all()
        if not rows:
            raise CaseNotFound(case_id)
        return Case.replay(case_id, (decode(row.kind, row.payload) for row in rows))
