"""Add draft/confirmed off-chain content versions.

Revision id and columns match the shared MySQL database that already ran this
migration during local development, so re-applying is a no-op there.
"""

import sqlalchemy as sa

from alembic import op

revision = "0005_content_versions"
down_revision = "0004_project_profiles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    version_id = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
    op.create_table(
        "content_versions",
        sa.Column("id", version_id, primary_key=True, autoincrement=True),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("chain_id", sa.BigInteger(), nullable=False),
        sa.Column("contract_address", sa.String(42), nullable=False),
        sa.Column("subject_key", sa.String(128), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("payload_json", sa.Text()),
        sa.Column("content_hash", sa.String(66), nullable=False),
        sa.Column("tx_hash", sa.String(66)),
        sa.Column("created_by", sa.String(42), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("confirmed_at", sa.BigInteger()),
        sa.UniqueConstraint(
            "kind",
            "chain_id",
            "contract_address",
            "subject_key",
            "version_no",
            name="uq_content_versions_subject_version",
        ),
    )


def downgrade() -> None:
    op.drop_table("content_versions")
