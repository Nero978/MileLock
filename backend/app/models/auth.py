from sqlalchemy import BigInteger, Column, ForeignKey, String, Table, Text

from app.db.base import metadata
from app.models.user import user_id_type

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

auth_sessions = Table(
    "auth_sessions",
    metadata,
    Column("id", String(32), primary_key=True),
    Column(
        "user_id",
        user_id_type,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("refresh_id_hash", String(64), nullable=False),
    Column("expires_at", BigInteger(), nullable=False, index=True),
)
