from sqlalchemy import BigInteger, Column, Integer, String, Table, Text, UniqueConstraint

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
