from functools import cache

from sqlalchemy import BigInteger, Column, MetaData, String, Table, Text, create_engine
from sqlalchemy.engine import Engine

from .settings import get_settings

metadata = MetaData()

wallet_challenges = Table(
    "wallet_challenges",
    metadata,
    Column("nonce", String(32), primary_key=True),
    Column("address", String(42), nullable=False),
    Column("message", Text(), nullable=False),
    Column("expires_at", BigInteger(), nullable=False, index=True),
)

wallet_sessions = Table(
    "wallet_sessions",
    metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("address", String(42), nullable=False),
    Column("expires_at", BigInteger(), nullable=False, index=True),
)


@cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3, "read_timeout": 5, "write_timeout": 5},
    )
