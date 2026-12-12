"""Bind delivery and dispute records to mined transactions."""

import sqlalchemy as sa

from alembic import op

revision = "0008_activity_bindings"
down_revision = "0007_term_bindings"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "activity_bindings",
        sa.Column(
            "content_id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            sa.ForeignKey("content_versions.id"),
            primary_key=True,
            autoincrement=False,
        ),
        sa.Column("chain_id", sa.BigInteger(), nullable=False),
        sa.Column("registry", sa.String(42), nullable=False),
        sa.Column("project_id", sa.String(78), nullable=False),
        sa.Column("milestone_id", sa.String(78), nullable=False),
        sa.Column("tx", sa.String(66), nullable=False),
        sa.Column("block_no", sa.BigInteger(), nullable=False),
        sa.Column("tx_index", sa.Integer(), nullable=False),
        sa.Column("chain_digest", sa.String(66)),
        sa.Column("client_share", sa.String(78)),
        sa.Column("freelancer_share", sa.String(78)),
        sa.UniqueConstraint("chain_id", "tx", name="uq_activity_tx"),
        sa.UniqueConstraint(
            "chain_id",
            "registry",
            "project_id",
            "milestone_id",
            "block_no",
            "tx_index",
            name="uq_activity_position",
        ),
    )


def downgrade():
    op.drop_table("activity_bindings")
