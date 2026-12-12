from fastapi import FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from .auth import router as auth_router
from .db import get_engine, wallet_challenges, wallet_sessions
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

    try:
        with get_engine().connect() as connection:
            connection.execute(select(wallet_challenges.c.nonce).limit(0))
            connection.execute(select(wallet_sessions.c.token_hash).limit(0))
    except (ValueError, SQLAlchemyError):
        raise HTTPException(
            status_code=503, detail="MySQL or the authentication schema unavailable"
        ) from None
    return {"status": "ok", "database": "connected"}
