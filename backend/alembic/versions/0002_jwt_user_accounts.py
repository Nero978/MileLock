"""Create user profiles and JWT sessions."""

import sqlalchemy as sa

from alembic import op

revision = "0002_jwt_user_accounts"
down_revision = "0001_wallet_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    user_id_type = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
    op.create_table(
        "users",
        sa.Column("id", user_id_type, primary_key=True, autoincrement=True),
        sa.Column("wallet_address", sa.String(42), nullable=False, unique=True),
        sa.Column("nickname", sa.String(80), nullable=False),
        sa.Column("email", sa.String(254)),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("updated_at", sa.BigInteger(), nullable=False),
    )
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "user_id", user_id_type, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("refresh_id_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])


def downgrade() -> None:
    op.drop_table("auth_sessions")
    op.drop_table("users")
