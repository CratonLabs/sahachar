"""The case record's event log, append-only.

Rows can be inserted, never updated, deleted or truncated: a trigger refuses it, so the
record is also its own audit trail (ADR 0005). Erasing a person's data at their request
will be its own, audited path (defaults-taken 16).
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SCHEMA = "sahachar"


def upgrade() -> None:
    op.create_table(
        "case_events",
        sa.Column("case_id", sa.Text, nullable=False),
        sa.Column("seq", sa.Integer, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("payload", JSONB, nullable=False),
        sa.Column(
            "stored_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.PrimaryKeyConstraint("case_id", "seq"),
        sa.CheckConstraint("seq >= 1", name="case_events_seq_from_one"),
        sa.CheckConstraint("kind IN ('turn_added', 'fact_recorded')", name="case_events_kind"),
        schema=SCHEMA,
    )
    op.execute(
        f"""
        CREATE FUNCTION {SCHEMA}.case_events_refuse_change() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'sahachar.case_events is append-only: % refused', TG_OP;
        END
        $$
        """
    )
    op.execute(
        f"""
        CREATE TRIGGER case_events_append_only
        BEFORE UPDATE OR DELETE ON {SCHEMA}.case_events
        FOR EACH ROW EXECUTE FUNCTION {SCHEMA}.case_events_refuse_change()
        """
    )
    op.execute(
        f"""
        CREATE TRIGGER case_events_no_truncate
        BEFORE TRUNCATE ON {SCHEMA}.case_events
        FOR EACH STATEMENT EXECUTE FUNCTION {SCHEMA}.case_events_refuse_change()
        """
    )


def downgrade() -> None:
    op.drop_table("case_events", schema=SCHEMA)
    op.execute(f"DROP FUNCTION {SCHEMA}.case_events_refuse_change()")
