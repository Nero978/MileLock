from fastapi import HTTPException, Request

from app.core.config import get_settings
from app.utils.jwt_session import SessionClaims, decode_token


def require_origin(request: Request) -> None:
    if request.headers.get("origin") != get_settings().origin:
        raise HTTPException(status_code=403, detail="Unexpected application origin")


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    return token if scheme.lower() == "bearer" else ""


def access_claims(request: Request) -> SessionClaims | None:
    return decode_token(bearer_token(request), "access", get_settings())


def require_access_claims(request: Request) -> SessionClaims:
    claims = access_claims(request)
    if claims is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return claims
