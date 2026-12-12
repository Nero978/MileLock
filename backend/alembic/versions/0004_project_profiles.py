"""Add off-chain project profile storage.

Schema matches the already-applied remote MySQL revision so fresh installs
and the shared database stay aligned without extra columns.
"""

import sqlalchemy as sa

from alembic import op

revision = "0004_project_profiles"
down_revision = "0003_remove_wallet_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    profile_id = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
    op.create_table(
        "project_profiles",
        sa.Column("id", profile_id, primary_key=True, autoincrement=True),
        sa.Column("chain_id", sa.BigInteger(), nullable=False),
        sa.Column("registry_address", sa.String(42), nullable=False),
        sa.Column("project_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False, server_default=""),
        sa.Column("brief", sa.Text(), nullable=False),
        sa.Column("requirements", sa.Text(), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("updated_at", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint(
            "chain_id",
            "registry_address",
            "project_id",
            name="uq_project_profiles_chain_registry_project",
        ),
    )


def downgrade() -> None:
    op.drop_table("project_profiles")
