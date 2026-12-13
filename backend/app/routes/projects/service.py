import time
from contextlib import contextmanager

from eth_utils import to_checksum_address
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.db.session import get_engine
from app.models import project_profiles, users
from app.routes.projects.status import ProjectStatuses
from app.schemas.project import (
    ProjectListItem,
    ProjectListResponse,
    ProjectParticipant,
    ProjectProfile,
    ProjectProfileBody,
    ProjectProfileName,
    ProjectProfilesBatchResponse,
    ProjectRole,
)
from app.utils.chain import (
    read_project_count,
    read_project_roles,
    require_client,
    role_of,
    rpc_call,
)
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


def empty_profile(
    chain_id: int,
    registry: str,
    project_id: int,
    participants: dict[ProjectRole, ProjectParticipant] | None = None,
) -> ProjectProfile:
    return ProjectProfile(
        chain_id=chain_id,
        registry_address=registry,
        project_id=project_id,
        name="",
        brief="",
        requirements="",
        created_at=0,
        updated_at=0,
        participants=participants or {},
    )


def row_profile(
    row, participants: dict[ProjectRole, ProjectParticipant] | None = None
) -> ProjectProfile:
    return ProjectProfile(
        chain_id=int(row["chain_id"]),
        registry_address=row["registry_address"],
        project_id=int(row["project_id"]),
        name=row["name"] or "",
        brief=row["brief"] or "",
        requirements=row["requirements"] or "",
        created_at=int(row["created_at"]),
        updated_at=int(row["updated_at"]),
        participants=participants or {},
    )


def get_profile(claims: SessionClaims, chain_id: int, registry_address: str, project_id: int):
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    registry = to_checksum_address(registry_address)
    wallet = wallet_for(claims)
    project = read_project_roles(registry, project_id, settings)
    is_participant = role_of(project, wallet) is not None
    addresses = {role: project[role] for role in ("client", "freelancer", "arbitrator")}
    with db_connection() as connection:
        row = None
        if is_participant:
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
        identity_rows = (
            connection.execute(
                select(users.c.wallet_address, users.c.nickname).where(
                    func.lower(users.c.wallet_address).in_(
                        [address.lower() for address in addresses.values()]
                    )
                )
            )
            .mappings()
            .all()
        )
    nicknames = {item["wallet_address"].lower(): item["nickname"] for item in identity_rows}
    participants = {
        role: ProjectParticipant(
            wallet_address=address,
            nickname=nicknames.get(address.lower()),
        )
        for role, address in addresses.items()
    }
    if not is_participant or row is None:
        return empty_profile(chain_id, registry, project_id, participants)
    return row_profile(row, participants)


def profile_names(chain_id: int, registry: str, project_ids: list[int]) -> dict[int, str]:
    if not project_ids:
        return {}
    with db_connection() as connection:
        rows = (
            connection.execute(
                select(project_profiles.c.project_id, project_profiles.c.name).where(
                    project_profiles.c.chain_id == chain_id,
                    project_profiles.c.registry_address == registry,
                    project_profiles.c.project_id.in_(project_ids),
                )
            )
            .mappings()
            .all()
        )
    return {int(row["project_id"]): row["name"] or "" for row in rows}


def list_projects(
    claims: SessionClaims,
    chain_id: int,
    registry_address: str,
    *,
    before: int | None,
    limit: int,
    role_filter: str,
    status_filter: str,
    title: str | None,
) -> ProjectListResponse:
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    registry = to_checksum_address(registry_address)
    wallet = wallet_for(claims)
    block = rpc_call("eth_blockNumber", [], settings)
    if not isinstance(block, str) or not block.startswith("0x"):
        raise HTTPException(502, "Missing project snapshot block")
    count = read_project_count(registry, settings, block=block)
    statuses = ProjectStatuses(registry, settings, block)
    upper = min(before, count) if before is not None else count
    query = (title or "").strip()

    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        with db_connection() as connection:
            candidate_ids = connection.scalars(
                select(project_profiles.c.project_id)
                .where(
                    project_profiles.c.chain_id == chain_id,
                    project_profiles.c.registry_address == registry,
                    project_profiles.c.project_id <= upper,
                    project_profiles.c.name.ilike(f"%{escaped}%", escape="\\"),
                )
                .order_by(project_profiles.c.project_id.desc())
            ).all()
        candidates = (int(project_id) for project_id in candidate_ids)
    else:
        candidates = iter(range(upper, 0, -1))

    matches = []
    for project_id in candidates:
        project = read_project_roles(registry, project_id, settings, block=block)
        project_role = role_of(project, wallet) or "viewer"
        if query and project_role == "viewer":
            continue
        if role_filter != "all" and project_role != role_filter:
            continue
        if status_filter == "accepted" and not project["accepted"]:
            continue
        if status_filter == "pending" and project["accepted"]:
            continue
        status = statuses.status(project_id, project)
        # Older clients use accepted to request all three post-acceptance states.
        if status_filter not in ("all", "accepted", status):
            continue
        matches.append((project_id, project, project_role, status))
        if len(matches) > limit:
            break

    has_more = len(matches) > limit
    page = matches[:limit]
    visible_ids = [
        project_id for project_id, _, project_role, _ in page if project_role != "viewer"
    ]
    names = profile_names(chain_id, registry, visible_ids)
    projects = [
        ProjectListItem(
            project_id=str(project_id),
            client=project["client"],
            freelancer=project["freelancer"],
            arbitrator=project["arbitrator"],
            accepted=project["accepted"],
            status=status,
            milestone_count=str(project["milestone_count"]),
            role=project_role,
            name=names.get(project_id, ""),
        )
        for project_id, project, project_role, status in page
    ]
    next_cursor = str(page[-1][0] - 1) if has_more and page else None
    return ProjectListResponse(projects=projects, next=next_cursor)


def list_profile_names(
    claims: SessionClaims,
    chain_id: int,
    registry_address: str,
    project_ids: list[int],
) -> ProjectProfilesBatchResponse:
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    registry = to_checksum_address(registry_address)
    wallet = wallet_for(claims)
    unique_ids = list(dict.fromkeys(project_ids))
    visible_ids = []
    for project_id in unique_ids:
        project = read_project_roles(registry, project_id, settings)
        if role_of(project, wallet) is not None:
            visible_ids.append(project_id)
    names = profile_names(chain_id, registry, visible_ids)
    return ProjectProfilesBatchResponse(
        profiles=[
            ProjectProfileName(project_id=str(project_id), name=names.get(project_id, ""))
            for project_id in unique_ids
            if project_id in visible_ids
        ]
    )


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
