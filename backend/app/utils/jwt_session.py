import hashlib
import re
import secrets
from dataclasses import dataclass

import jwt
from fastapi import HTTPException
from sqlalchemy import and_

from app.core.config import Settings
from app.models import auth_sessions

ACCESS_TTL = 10 * 60
ACCESS_VERSION = 2
REFRESH_TTL = 7 * 24 * 60 * 60
ISSUER = "milelock"


def hash_id(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def require_jwt_key(settings: Settings) -> str:
    if settings.jwt_key is None:
        raise HTTPException(status_code=503, detail="JWT signing key unavailable")
    return settings.jwt_key


@dataclass(frozen=True)
class SessionClaims:
    user_id: int
    session_id: str
    token_id: str

    def condition(self):
        return and_(auth_sessions.c.id == self.session_id, auth_sessions.c.user_id == self.user_id)

    def refresh_condition(self):
        return self.condition() & (auth_sessions.c.refresh_id_hash == hash_id(self.token_id))


def decode_token(token: str, use: str, settings: Settings) -> SessionClaims | None:
    if not token or len(token) > 2048:
        return None
    key = require_jwt_key(settings)
    try:
        payload = jwt.decode(
            token,
            key,
            algorithms=["HS256"],
            audience=settings.origin,
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub", "sid", "jti", "token_use", "aud", "iss"]},
        )
        if (
            payload["token_use"] != use
            or (
                use == "access"
                and (
                    payload.get("ver") != ACCESS_VERSION
                    or not 0 < payload["exp"] - payload["iat"] <= ACCESS_TTL
                )
            )
            or not re.fullmatch(r"[1-9][0-9]{0,18}", payload["sub"])
            or int(payload["sub"]) >= 2**63
            or not isinstance(payload["sid"], str)
            or not re.fullmatch(r"[0-9a-f]{32}", payload["sid"])
            or not re.fullmatch(r"[0-9a-f]{32}", payload["jti"])
        ):
            return None
    except (jwt.InvalidTokenError, TypeError, ValueError):
        return None
    return SessionClaims(int(payload["sub"]), payload["sid"], payload["jti"])


def issue_tokens(user_id: int, session_id: str, now: int, deadline: int, settings: Settings):
    key = require_jwt_key(settings)
    base = {
        "sub": str(user_id),
        "sid": session_id,
        "iat": now,
        "iss": ISSUER,
        "aud": settings.origin,
    }
    refresh_id = secrets.token_hex(16)
    access = jwt.encode(
        {
            **base,
            "jti": secrets.token_hex(16),
            "token_use": "access",
            "ver": ACCESS_VERSION,
            "exp": min(now + ACCESS_TTL, deadline),
        },
        key,
        algorithm="HS256",
    )
    refresh = jwt.encode(
        {**base, "jti": refresh_id, "token_use": "refresh", "exp": deadline}, key, algorithm="HS256"
    )
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer"}, hash_id(
        refresh_id
    )
