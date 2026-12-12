"""Create wallet authentication tables."""

import sqlalchemy as sa

from alembic import op

revision = "0001_wallet_auth"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "wallet_challenges",
        sa.Column("nonce", sa.String(32), primary_key=True),
        sa.Column("address", sa.String(42), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_wallet_challenges_expires_at", "wallet_challenges", ["expires_at"])
    op.create_table(
        "wallet_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("address", sa.String(42), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_wallet_sessions_expires_at", "wallet_sessions", ["expires_at"])


def downgrade() -> None:
    op.drop_table("wallet_sessions")
    op.drop_table("wallet_challenges")
