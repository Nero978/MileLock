"""Link original terms and proposals to immutable, verified content."""

import sqlalchemy as sa

from alembic import op

revision = "0007_term_bindings"
down_revision = "0006_profile_email"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "term_bindings",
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
        sa.Column("proposal_id", sa.String(78), nullable=False),
        sa.Column("base_version", sa.String(20), nullable=False),
        sa.Column("amount", sa.String(78), nullable=False),
        sa.Column("due_at", sa.String(20), nullable=False),
        sa.UniqueConstraint(
            "chain_id",
            "registry",
            "project_id",
            "milestone_id",
            "proposal_id",
            name="uq_term_binding",
        ),
    )


def downgrade() -> None:
    op.drop_table("term_bindings")
