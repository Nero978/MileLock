from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Path, Query, Response

from app.routes.auth.dependencies import require_access_claims
from app.routes.projects import service, timeline
from app.schemas.project import ProjectProfile, ProjectProfileBody, TimelinePage
from app.utils.jwt_session import SessionClaims

router = APIRouter(prefix="/projects", tags=["project profiles"])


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
