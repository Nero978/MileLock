"""Index finalized contract logs for the project timeline."""

import sqlalchemy as sa

from alembic import op

revision = "0009_project_event_index"
down_revision = "0008_activity_bindings"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "event_index_cursors",
        sa.Column("chain_id", sa.BigInteger(), primary_key=True, autoincrement=False),
        sa.Column("registry", sa.String(42), primary_key=True),
        sa.Column("start_block", sa.BigInteger(), nullable=False),
        sa.Column("next_block", sa.BigInteger(), nullable=False),
        sa.Column("generation", sa.String(36), nullable=False),
    )
    op.create_table(
        "project_events",
        sa.Column("chain_id", sa.BigInteger(), primary_key=True, autoincrement=False),
        sa.Column("tx_hash", sa.String(66), primary_key=True),
        sa.Column("log_index", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("registry", sa.String(42), nullable=False),
        sa.Column("project_id", sa.String(78), nullable=False),
        sa.Column("milestone_id", sa.String(78)),
        sa.Column("proposal_id", sa.String(78)),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("actor", sa.String(42)),
        sa.Column("block_number", sa.BigInteger(), nullable=False),
        sa.Column("block_time", sa.BigInteger(), nullable=False),
        sa.Column("details_json", sa.Text(), nullable=False),
    )
    op.create_index(
        "ix_project_events_timeline",
        "project_events",
        ["chain_id", "registry", "project_id", "block_number", "log_index"],
    )


def downgrade():
    op.drop_table("project_events")
    op.drop_table("event_index_cursors")
