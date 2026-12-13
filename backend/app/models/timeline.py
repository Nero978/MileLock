from sqlalchemy import BigInteger, Column, Index, Integer, String, Table, Text

from app.db.base import metadata

index_cursors = Table(
    "event_index_cursors",
    metadata,
    Column("chain_id", BigInteger(), primary_key=True, autoincrement=False),
    Column("registry", String(42), primary_key=True),
    Column("funds_next_block", BigInteger()),
    Column("start_block", BigInteger(), nullable=False),
    Column("next_block", BigInteger(), nullable=False),
    Column("generation", String(36), nullable=False),
    Column("lease_until", BigInteger(), nullable=False, server_default="0"),
    Column("retry_after", BigInteger(), nullable=False, server_default="0"),
    Column("sync_state", String(12), nullable=False, server_default="idle"),
)

project_events = Table(
    "project_events",
    metadata,
    Column("chain_id", BigInteger(), primary_key=True, autoincrement=False),
    Column("tx_hash", String(66), primary_key=True),
    Column("log_index", Integer(), primary_key=True, autoincrement=False),
    Column("registry", String(42), nullable=False),
    Column("project_id", String(78), nullable=False),
    Column("milestone_id", String(78)),
    Column("proposal_id", String(78)),
    Column("kind", String(32), nullable=False),
    Column("actor", String(42)),
    Column("block_number", BigInteger(), nullable=False),
    Column("block_time", BigInteger(), nullable=False),
    Column("details_json", Text(), nullable=False),
    Index(
        "ix_project_events_timeline",
        "chain_id",
        "registry",
        "project_id",
        "block_number",
        "log_index",
    ),
)

fund_entries = Table(
    "fund_entries",
    metadata,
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
    Index("ix_fund_account", "chain_id", "registry", "account", "block_number", "log_index"),
)
