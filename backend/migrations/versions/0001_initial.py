"""Create every table, the full-text index and the missing-files view.

The SQL is kept in a file of its own, because Alembic cannot describe the full-text
index, its triggers or the view.
"""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def statements(sql: str) -> Iterator[str]:
    statement = ""
    for line in sql.splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            yield statement
            statement = ""


def upgrade() -> None:
    connection = op.get_bind()
    for statement in statements(Path(__file__).with_suffix(".sql").read_text("utf-8")):
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    raise NotImplementedError("Restore a backup instead of undoing the first migration.")
