from sqlalchemy import BigInteger, Column, ForeignKey, Index, Integer, String, Table

from app.db.base import metadata

user_id_type = BigInteger().with_variant(Integer(), "sqlite")

users = Table(
    "users",
    metadata,
    Column("id", user_id_type, primary_key=True, autoincrement=True),
    Column("wallet_address", String(42), nullable=False, unique=True),
    Column("nickname", String(80), nullable=False),
    Column("email", String(254)),
    Column("email_normalized", String(254)),
    Index("uq_users_email_normalized", "email_normalized", unique=True),
    Column("email_verified_at", BigInteger()),
    Column("created_at", BigInteger(), nullable=False),
    Column("updated_at", BigInteger(), nullable=False),
)

email_verifications = Table(
    "email_verifications",
    metadata,
    Column("user_id", user_id_type, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("email", String(254), nullable=False),
    Column("nonce", String(32), nullable=False),
    Column("code_hash", String(64), nullable=False),
    Column("attempts", Integer, nullable=False),
    Column("sent_at", BigInteger, nullable=False),
)
