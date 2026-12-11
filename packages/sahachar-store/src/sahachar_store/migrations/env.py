"""Alembic's environment: the connection is handed in by `sahachar_store.migrate`."""

from alembic import context

from sahachar_store.schema import SCHEMA, metadata

connection = context.config.attributes["connection"]
context.configure(
    connection=connection,
    target_metadata=metadata,
    version_table_schema=SCHEMA,
)
with context.begin_transaction():
    context.run_migrations()
