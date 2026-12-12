from fastapi import HTTPException, Request

from app.core.config import get_settings


def require_origin(request: Request) -> None:
    if request.headers.get("origin") != get_settings().origin:
        raise HTTPException(status_code=403, detail="Unexpected application origin")


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    return token if scheme.lower() == "bearer" else ""
