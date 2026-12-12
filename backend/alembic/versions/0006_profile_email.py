"""Keep legacy emails unverified until ownership is confirmed."""

import sqlalchemy as sa

from alembic import op

revision = "0006_profile_email"
down_revision = "0005_content_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("email_verified_at", sa.BigInteger()))
    op.add_column("users", sa.Column("email_normalized", sa.String(254)))
    op.create_index("uq_users_email_normalized", "users", ["email_normalized"], unique=True)
    op.create_table(
        "email_verifications",
        sa.Column(
            "user_id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("nonce", sa.String(32), nullable=False),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("sent_at", sa.BigInteger(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("email_verifications")
    op.drop_index("uq_users_email_normalized", table_name="users")
    op.drop_column("users", "email_normalized")
    op.drop_column("users", "email_verified_at")
