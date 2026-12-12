from fastapi import FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from .auth import router as auth_router
from .db import auth_sessions, get_engine, users, wallet_challenges
from .settings import get_settings

app = FastAPI(title="MileLock API", version="0.1.0")
app.include_router(auth_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"service": "milelock-api", "status": "ok"}


@app.get("/api/ready")
def readiness() -> dict[str, str]:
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
