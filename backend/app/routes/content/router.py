from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.routes.auth.dependencies import require_access_claims
from app.routes.content import service
from app.schemas.content import (
    BoundActivity,
    BoundTerms,
    ContentConfirmRequest,
    ContentDraftRequest,
    ContentHashOnlyRequest,
    ContentHashResponse,
    ContentPayload,
    ContentVersion,
)
from app.utils.jwt_session import SessionClaims

router = APIRouter(prefix="/content", tags=["content versions"])


@router.post("/hash", response_model=ContentHashResponse)
def compute_hash(payload: ContentPayload):
    return service.hash_payload(payload)


@router.get("/versions", response_model=list[ContentVersion])
def list_versions(
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
    kind: Annotated[str, Query()],
    chain_id: Annotated[int, Query()],
    contract_address: Annotated[str, Query()],
    subject_key: Annotated[str, Query()],
):
    response.headers["Cache-Control"] = "no-store"
    return service.list_versions(
        claims,
        kind=kind,
        chain_id=chain_id,
        contract_address=contract_address,
        subject_key=subject_key,
    )


@router.post("/versions", response_model=ContentVersion)
def create_draft(
    payload: ContentDraftRequest,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.create_draft(claims, payload)


@router.post("/versions/hash-only", response_model=ContentVersion)
def register_hash_only(
    payload: ContentHashOnlyRequest,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.register_hash_only(claims, payload)


@router.patch("/versions/{version_id}", response_model=ContentVersion)
def update_draft(
    version_id: int,
    payload: ContentPayload,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.update_draft(claims, version_id, payload)


@router.post("/versions/{version_id}/confirm", response_model=ContentVersion)
def confirm_version(
    version_id: int,
    payload: ContentConfirmRequest,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.confirm_version(claims, version_id, payload)


@router.post("/terms/recover", response_model=ContentVersion)
def recover_terms(
    payload: ContentConfirmRequest,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
    content_hash: Annotated[str, Query(pattern=r"^0x[0-9a-fA-F]{64}$")],
):
    response.headers["Cache-Control"] = "no-store"
    return service.confirm_version(claims, None, payload, recovery_hash=content_hash.lower())


@router.get("/terms", response_model=list[BoundTerms])
def list_terms(
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
    chain_id: int,
    registry: Annotated[str, Query(pattern=r"^0x[0-9a-fA-F]{40}$")],
    project_id: Annotated[int, Query(gt=0, lt=2**256)],
    milestone_id: Annotated[int, Query(gt=0, lt=2**256)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.list_terms(claims, chain_id, registry, project_id, milestone_id)


@router.get("/activity", response_model=list[BoundActivity])
def list_activity(
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
    chain_id: int,
    registry: Annotated[str, Query(pattern=r"^0x[0-9a-fA-F]{40}$")],
    project_id: Annotated[int, Query(gt=0, lt=2**256)],
    milestone_id: Annotated[int, Query(gt=0, lt=2**256)],
):
    response.headers["Cache-Control"] = "no-store"
    return service.list_activity(claims, chain_id, registry, project_id, milestone_id)
