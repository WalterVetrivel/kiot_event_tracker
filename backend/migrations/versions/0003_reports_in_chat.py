"""Remember which chat message made a report, so the chat can show its card again."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE reports ADD COLUMN message_id INTEGER"
        " REFERENCES chat_messages(id) ON DELETE SET NULL"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE reports DROP COLUMN message_id")
