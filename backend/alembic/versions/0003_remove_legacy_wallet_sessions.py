"""Remove unused Cookie sessions after the JWT authentication migration.

Downgrade recreates the legacy schema, but cannot restore deleted session data.
"""

import sqlalchemy as sa

from alembic import op

revision = "0003_remove_wallet_sessions"
down_revision = "0002_jwt_user_accounts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table("wallet_sessions")


def downgrade() -> None:
    op.create_table(
        "wallet_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("address", sa.String(42), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_wallet_sessions_expires_at", "wallet_sessions", ["expires_at"])
