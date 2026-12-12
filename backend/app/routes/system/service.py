from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.db.session import get_engine
from app.models import auth_sessions, users, wallet_challenges


def get_health() -> dict[str, str]:
    return {"service": "milelock-api", "status": "ok"}


def get_readiness() -> dict[str, str]:
    if not get_settings().mysql_host:
        return {"status": "ok", "database": "not configured"}

    if get_settings().jwt_key is None:
        raise HTTPException(status_code=503, detail="JWT signing key unavailable")

    try:
        with get_engine().connect() as connection:
            connection.execute(select(wallet_challenges.c.nonce).limit(0))
            connection.execute(select(users.c.id).limit(0))
            connection.execute(select(auth_sessions.c.refresh_id_hash).limit(0))
    except (ValueError, SQLAlchemyError):
        raise HTTPException(
            status_code=503, detail="MySQL or the authentication schema unavailable"
        ) from None
    return {"status": "ok", "database": "connected"}
