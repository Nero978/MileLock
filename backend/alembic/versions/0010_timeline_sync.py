"""Persist per-deployment refresh leases and cooldowns across API workers."""

import sqlalchemy as sa

from alembic import op

revision = "0010_timeline_sync"
down_revision = "0009_project_event_index"
branch_labels = None
depends_on = None


def upgrade():
    for name in ("lease_until", "retry_after"):
        op.add_column(
            "event_index_cursors",
            sa.Column(name, sa.BigInteger(), nullable=False, server_default="0"),
        )
    op.add_column(
        "event_index_cursors",
        sa.Column("sync_state", sa.String(12), nullable=False, server_default="idle"),
    )


def downgrade():
    for name in ("sync_state", "retry_after", "lease_until"):
        op.drop_column("event_index_cursors", name)
