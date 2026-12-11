"""The tables, as the code reads and writes them. Migrations create them with explicit
steps (`migrations/versions/`), never from this module, so history does not move."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

SCHEMA = "sahachar"

metadata = sa.MetaData(schema=SCHEMA)

case_events = sa.Table(
    "case_events",
    metadata,
    sa.Column("case_id", sa.Text, primary_key=True),
    sa.Column("seq", sa.Integer, primary_key=True),
    sa.Column("kind", sa.Text, nullable=False),
    sa.Column("payload", JSONB, nullable=False),
    sa.Column(
        "stored_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    ),
)
