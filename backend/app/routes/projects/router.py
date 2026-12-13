from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Path, Query, Response

from app.routes.auth.dependencies import require_access_claims
from app.routes.projects import service, timeline
from app.schemas.project import (
    ProjectListResponse,
    ProjectProfile,
    ProjectProfileBody,
    ProjectProfilesBatchRequest,
    ProjectProfilesBatchResponse,
    ProjectStatus,
    TimelinePage,
)
from app.utils.jwt_session import SessionClaims

router = APIRouter(prefix="/projects", tags=["project profiles"])


@router.get(
    "/{chain_id}/{registry_address}",
    response_model=ProjectListResponse,
)
def read_projects(
    chain_id: int,
    registry_address: str,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
    before: Annotated[int | None, Query(gt=0, lt=2**256)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
    role: Annotated[str, Query(pattern="^(all|client|freelancer|arbitrator|viewer)$")] = "all",
    status: ProjectStatus | Literal["all", "accepted"] = "all",
    title: Annotated[str | None, Query(max_length=120)] = None,
):
    response.headers["Cache-Control"] = "no-store"
    return service.list_projects(
        claims,
        chain_id,
        registry_address,
        before=before,
        limit=limit,
        role_filter=role,
        status_filter=status,
        title=title,
    )


@router.post(
    "/{chain_id}/{registry_address}/profiles/batch",
    response_model=ProjectProfilesBatchResponse,
)
def read_profile_names(
    chain_id: int,
    registry_address: str,
    payload: ProjectProfilesBatchRequest,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.list_profile_names(claims, chain_id, registry_address, payload.project_ids)


@router.get(
    "/{chain_id}/{registry_address}/{project_id}",
    response_model=ProjectProfile,
)
def read_profile(
    chain_id: int,
    registry_address: str,
    project_id: int,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.get_profile(claims, chain_id, registry_address, project_id)


@router.put(
    "/{chain_id}/{registry_address}/{project_id}",
    response_model=ProjectProfile,
)
def write_profile(
    chain_id: int,
    registry_address: str,
    project_id: int,
    payload: ProjectProfileBody,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.upsert_profile(claims, chain_id, registry_address, project_id, payload)


@router.get("/{chain_id}/{registry_address}/{project_id}/timeline", response_model=TimelinePage)
def read_timeline(
    background_tasks: BackgroundTasks,
    chain_id: int,
    registry_address: Annotated[str, Path(pattern=r"^0x[0-9a-fA-F]{40}$")],
    project_id: Annotated[int, Path(gt=0, lt=2**256)],
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
    before: Annotated[str | None, Query(pattern=r"^[0-9]{1,18}:[0-9]{1,9}$")] = None,
    refresh: bool = True,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
):
    response.headers["Cache-Control"] = "no-store"
    return timeline.get_timeline(
        claims,
        chain_id,
        registry_address,
        project_id,
        before,
        limit,
        background_tasks if refresh and before is None else None,
    )
