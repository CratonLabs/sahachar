"""A case's log may begin with `case_opened`: an opened case with nothing else in it can
be stored and found. Only the kind constraint changes; no row is touched."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "sahachar"


def upgrade() -> None:
    op.drop_constraint("case_events_kind", "case_events", schema=SCHEMA, type_="check")
    op.create_check_constraint(
        "case_events_kind",
        "case_events",
        "kind IN ('case_opened', 'turn_added', 'fact_recorded')",
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_constraint("case_events_kind", "case_events", schema=SCHEMA, type_="check")
    op.create_check_constraint(
        "case_events_kind",
        "case_events",
        "kind IN ('turn_added', 'fact_recorded')",
        schema=SCHEMA,
    )
