import time
from contextlib import contextmanager

from eth_utils import to_checksum_address
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.db.session import get_engine
from app.models import project_profiles, users
from app.schemas.project import ProjectProfile, ProjectProfileBody
from app.utils.chain import require_client, require_participant
from app.utils.jwt_session import SessionClaims


@contextmanager
def db_connection():
    try:
        engine = get_engine()
        with engine.begin() as connection:
            yield connection
    except (ValueError, SQLAlchemyError):
        raise HTTPException(status_code=503, detail="Project database unavailable") from None


def wallet_for(claims: SessionClaims) -> str:
    with db_connection() as connection:
        address = connection.scalar(
            select(users.c.wallet_address).where(users.c.id == claims.user_id)
        )
    if not address:
        raise HTTPException(status_code=401, detail="Authentication required")
    return to_checksum_address(address)


def empty_profile(chain_id: int, registry: str, project_id: int) -> ProjectProfile:
    return ProjectProfile(
        chain_id=chain_id,
        registry_address=registry,
        project_id=project_id,
        name="",
        brief="",
        requirements="",
        created_at=0,
        updated_at=0,
    )


def row_profile(row) -> ProjectProfile:
    return ProjectProfile(
        chain_id=int(row["chain_id"]),
        registry_address=row["registry_address"],
        project_id=int(row["project_id"]),
        name=row["name"] or "",
        brief=row["brief"] or "",
        requirements=row["requirements"] or "",
        created_at=int(row["created_at"]),
        updated_at=int(row["updated_at"]),
    )


def get_profile(claims: SessionClaims, chain_id: int, registry_address: str, project_id: int):
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    registry = to_checksum_address(registry_address)
    wallet = wallet_for(claims)
    require_participant(registry, project_id, wallet, settings)
    with db_connection() as connection:
        row = (
            connection.execute(
                select(project_profiles).where(
                    project_profiles.c.chain_id == chain_id,
                    project_profiles.c.registry_address == registry,
                    project_profiles.c.project_id == project_id,
                )
            )
            .mappings()
            .one_or_none()
        )
    return row_profile(row) if row else empty_profile(chain_id, registry, project_id)


def upsert_profile(
    claims: SessionClaims,
    chain_id: int,
    registry_address: str,
    project_id: int,
    payload: ProjectProfileBody,
):
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    registry = to_checksum_address(registry_address)
    wallet = wallet_for(claims)
    require_client(registry, project_id, wallet, settings)
    now = int(time.time())
    fields = {
        "chain_id": chain_id,
        "registry_address": registry,
        "project_id": project_id,
        "name": payload.name.strip(),
        "brief": payload.brief.strip(),
        "requirements": payload.requirements.strip(),
        "created_at": now,
        "updated_at": now,
    }
    with db_connection() as connection:
        if connection.dialect.name == "sqlite":
            statement = (
                sqlite_insert(project_profiles)
                .values(**fields)
                .on_conflict_do_update(
                    index_elements=[
                        project_profiles.c.chain_id,
                        project_profiles.c.registry_address,
                        project_profiles.c.project_id,
                    ],
                    set_={
                        "name": fields["name"],
                        "brief": fields["brief"],
                        "requirements": fields["requirements"],
                        "updated_at": now,
                    },
                )
            )
        else:
            statement = (
                mysql_insert(project_profiles)
                .values(**fields)
                .on_duplicate_key_update(
                    name=fields["name"],
                    brief=fields["brief"],
                    requirements=fields["requirements"],
                    updated_at=now,
                )
            )
        connection.execute(statement)
        row = (
            connection.execute(
                select(project_profiles).where(
                    project_profiles.c.chain_id == chain_id,
                    project_profiles.c.registry_address == registry,
                    project_profiles.c.project_id == project_id,
                )
            )
            .mappings()
            .one()
        )
    return row_profile(row)
