"""Tiny in-place upgrades for databases created by earlier versions.

`Base.metadata.create_all` creates missing tables but never alters existing
ones, so columns added later are patched in here (SQLite ADD COLUMN).
"""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

_ADDED_COLUMNS = {
    # table: [(column, DDL type)]
    "sessions": [("user_id", "VARCHAR(32) REFERENCES users(id)")],
}


def upgrade(engine: Engine) -> None:
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    with engine.begin() as conn:
        for table, columns in _ADDED_COLUMNS.items():
            if table not in tables:
                continue
            existing = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in columns:
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                    conn.execute(text(f"CREATE INDEX IF NOT EXISTS ix_{table}_{name} ON {table} ({name})"))
