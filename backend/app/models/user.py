from sqlalchemy import BigInteger, Column, Integer, String, Table

from app.db.base import metadata

user_id_type = BigInteger().with_variant(Integer(), "sqlite")

users = Table(
    "users",
    metadata,
    Column("id", user_id_type, primary_key=True, autoincrement=True),
    Column("wallet_address", String(42), nullable=False, unique=True),
    Column("nickname", String(80), nullable=False),
    Column("email", String(254)),
    Column("created_at", BigInteger(), nullable=False),
    Column("updated_at", BigInteger(), nullable=False),
)
