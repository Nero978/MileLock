from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.routes.auth import service
from app.routes.auth.dependencies import access_claims, bearer_token, require_origin
from app.schemas.auth import (
    ChallengeRequest,
    LoginSession,
    LogoutRequest,
    RefreshRequest,
    TokenSession,
    VerifyRequest,
)
from app.utils.jwt_session import SessionClaims

router = APIRouter(prefix="/auth", tags=["wallet authentication"])


@router.post("/challenge")
def challenge(payload: ChallengeRequest, request: Request, response: Response) -> dict[str, str]:
    require_origin(request)
    result = service.create_challenge(payload)
    response.headers["Cache-Control"] = "no-store"
    return result


@router.post("/verify", response_model=TokenSession)
def verify(payload: VerifyRequest, request: Request, response: Response):
    require_origin(request)
    result = service.verify_challenge(payload, bearer_token(request))
    response.headers["Cache-Control"] = "no-store"
    return result


@router.get("/session", response_model=LoginSession)
def session(response: Response, claims: Annotated[SessionClaims | None, Depends(access_claims)]):
    response.headers["Cache-Control"] = "no-store"
    return service.get_session(claims)


@router.post("/refresh", response_model=TokenSession)
def refresh(payload: RefreshRequest, request: Request, response: Response):
    require_origin(request)
    result = service.refresh_session(payload)
    response.headers["Cache-Control"] = "no-store"
    return result


@router.post("/logout", status_code=204)
def logout(payload: LogoutRequest, request: Request) -> Response:
    require_origin(request)
    service.revoke_session(payload, bearer_token(request))
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
