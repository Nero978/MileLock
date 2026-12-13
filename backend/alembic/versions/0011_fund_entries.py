"""Account ledger with a separate backfill position."""

from sqlalchemy import BigInteger, Column, Integer, String

from alembic import op

revision = "0011_fund_entries"
down_revision = "0010_timeline_sync"


def upgrade():
    op.add_column("event_index_cursors", Column("funds_next_block", BigInteger()))
    op.create_table(
        "fund_entries",
        Column("chain_id", BigInteger(), primary_key=True),
        Column("tx_hash", String(66), primary_key=True),
        Column("log_index", Integer(), primary_key=True),
        Column("account", String(42), primary_key=True),
        Column("registry", String(42), nullable=False),
        Column("project_id", String(78)),
        Column("milestone_id", String(78)),
        Column("kind", String(16), nullable=False),
        Column("amount", String(78), nullable=False),
        Column("block_number", BigInteger(), nullable=False),
        Column("block_time", BigInteger(), nullable=False),
    )
    op.create_index(
        "ix_fund_account",
        "fund_entries",
        ["chain_id", "registry", "account", "block_number", "log_index"],
    )


def downgrade():
    op.drop_table("fund_entries")
    op.drop_column("event_index_cursors", "funds_next_block")
