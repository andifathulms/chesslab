"""Migration helpers for Postgres/TimescaleDB-only operations."""


def run_pg_sql(sql: str):
    """
    Return a RunPython callable that executes ``sql`` only on PostgreSQL.

    Lets TimescaleDB-specific migrations (CREATE EXTENSION, create_hypertable)
    no-op on sqlite so the test suite can run without TimescaleDB, while still
    running against the real Postgres/TimescaleDB database in dev/prod.
    """

    def _inner(apps, schema_editor):
        if schema_editor.connection.vendor == "postgresql":
            schema_editor.execute(sql)

    return _inner
