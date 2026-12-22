"""Decide which files are missing by India's date, whatever the computer's time zone is."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

VIEW = """
CREATE VIEW missing_documents AS
SELECT e.id AS event_id, need.type
FROM events e
LEFT JOIN categories c ON c.id = e.category_id
JOIN (SELECT 'circular' AS type UNION ALL SELECT 'profile'
      UNION ALL SELECT 'attendance' UNION ALL SELECT 'report') need
WHERE e.state = 'approved' AND e.deleted_at IS NULL
  AND CASE need.type WHEN 'circular' THEN e.start_date <= {today} ELSE e.end_date < {today} END
  AND (need.type <> 'profile' OR coalesce(c.needs_resource_person, 1) = 1)
  AND NOT EXISTS (SELECT 1 FROM documents d WHERE d.event_id = e.id AND d.type = need.type)
"""


def upgrade() -> None:
    op.execute("DROP VIEW missing_documents")
    op.execute(VIEW.format(today="date('now', '+330 minutes')"))


def downgrade() -> None:
    op.execute("DROP VIEW missing_documents")
    op.execute(VIEW.format(today="date('now', 'localtime')"))
