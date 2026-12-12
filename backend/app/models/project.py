from sqlalchemy import (
    BigInteger,
    Column,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)

from app.db.base import metadata
from app.models.user import user_id_type

project_profiles = Table(
    "project_profiles",
    metadata,
    Column("id", user_id_type, primary_key=True, autoincrement=True),
    Column("chain_id", BigInteger(), nullable=False),
    Column("registry_address", String(42), nullable=False),
    Column("project_id", BigInteger(), nullable=False),
    Column("name", String(120), nullable=False, server_default=""),
    Column("brief", Text(), nullable=False),
    Column("requirements", Text(), nullable=False),
    Column("created_at", BigInteger(), nullable=False),
    Column("updated_at", BigInteger(), nullable=False),
    UniqueConstraint(
        "chain_id",
        "registry_address",
        "project_id",
        name="uq_project_profiles_chain_registry_project",
    ),
)

content_versions = Table(
    "content_versions",
    metadata,
    Column("id", user_id_type, primary_key=True, autoincrement=True),
    Column("kind", String(32), nullable=False),
    Column("chain_id", BigInteger(), nullable=False),
    Column("contract_address", String(42), nullable=False),
    Column("subject_key", String(128), nullable=False),
    Column("version_no", Integer(), nullable=False),
    Column("status", String(16), nullable=False),
    Column("payload_json", Text()),
    Column("content_hash", String(66), nullable=False),
    Column("tx_hash", String(66)),
    Column("created_by", String(42), nullable=False),
    Column("created_at", BigInteger(), nullable=False),
    Column("confirmed_at", BigInteger()),
    UniqueConstraint(
        "kind",
        "chain_id",
        "contract_address",
        "subject_key",
        "version_no",
        name="uq_content_versions_subject_version",
    ),
)

# One immutable transaction binding per draft. Version numbers on content_versions
# count drafts, not effective on-chain terms.
term_bindings = Table(
    "term_bindings",
    metadata,
    Column(
        "content_id",
        user_id_type,
        ForeignKey("content_versions.id"),
        primary_key=True,
        autoincrement=False,
    ),
    Column("chain_id", BigInteger(), nullable=False),
    Column("registry", String(42), nullable=False),
    Column("project_id", String(78), nullable=False),
    Column("milestone_id", String(78), nullable=False),
    Column("proposal_id", String(78), nullable=False),
    Column("base_version", String(20), nullable=False),
    Column("amount", String(78), nullable=False),
    Column("due_at", String(20), nullable=False),
    UniqueConstraint(
        "chain_id", "registry", "project_id", "milestone_id", "proposal_id", name="uq_term_binding"
    ),
)

activity_bindings = Table(
    "activity_bindings",
    metadata,
    Column(
        "content_id",
        user_id_type,
        ForeignKey("content_versions.id"),
        primary_key=True,
        autoincrement=False,
    ),
    Column("chain_id", BigInteger(), nullable=False),
    Column("registry", String(42), nullable=False),
    Column("project_id", String(78), nullable=False),
    Column("milestone_id", String(78), nullable=False),
    Column("tx", String(66), nullable=False),
    Column("block_no", BigInteger(), nullable=False),
    Column("tx_index", Integer(), nullable=False),
    Column("chain_digest", String(66)),
    Column("client_share", String(78)),
    Column("freelancer_share", String(78)),
    UniqueConstraint("chain_id", "tx", name="uq_activity_tx"),
    UniqueConstraint(
        "chain_id",
        "registry",
        "project_id",
        "milestone_id",
        "block_no",
        "tx_index",
        name="uq_activity_position",
    ),
)
