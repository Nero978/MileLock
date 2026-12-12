from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.routes.auth.dependencies import require_access_claims
from app.routes.projects import service
from app.schemas.project import ProjectProfile, ProjectProfileBody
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
