import hashlib
import re
import secrets
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from urllib.parse import urlsplit

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_keys.exceptions import BadSignature
from eth_utils import to_checksum_address
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, insert, select
from sqlalchemy.exc import SQLAlchemyError

from .db import get_engine, wallet_challenges, wallet_sessions
from .settings import get_settings

router = APIRouter(prefix="/api/auth", tags=["wallet authentication"])
CHALLENGE_TTL = 5 * 60
SESSION_TTL = 8 * 60 * 60
SESSION_COOKIE = "milelock_session"
COOKIE_PATH = "/api"


class ChallengeRequest(BaseModel):
    address: str = Field(pattern=r"^0x[0-9a-fA-F]{40}$")


class VerifyRequest(BaseModel):
    nonce: str = Field(pattern=r"^[0-9a-f]{32}$")
    signature: str = Field(pattern=r"^0x[0-9a-fA-F]{130}$")


@contextmanager
def auth_connection():
    try:
        engine = get_engine()
        with engine.begin() as connection:
            yield connection
    except (ValueError, SQLAlchemyError):
        raise HTTPException(status_code=503, detail="Authentication database unavailable") from None


def require_origin(request: Request) -> None:
    if request.headers.get("origin") != get_settings().origin:
        raise HTTPException(status_code=403, detail="Unexpected application origin")


def make_message(address: str, nonce: str, origin: str, now: int) -> str:
    issued_at = (
        datetime.fromtimestamp(now, UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    )
    expires_at = (
        datetime.fromtimestamp(now + CHALLENGE_TTL, UTC)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )
    domain = urlsplit(origin).netloc
    return (
        f"{domain} wants you to sign in with your Ethereum account:\n{address}\n\n"
        f"Sign in to MileLock.\n\nURI: {origin}\nVersion: 1\nChain ID: 11155111\n"
        f"Nonce: {nonce}\nIssued At: {issued_at}\nExpiration Time: {expires_at}"
    )


def token_hash(request: Request) -> str | None:
    token = request.cookies.get(SESSION_COOKIE, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        return None
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/challenge")
def challenge(payload: ChallengeRequest, request: Request, response: Response) -> dict[str, str]:
    require_origin(request)
    now = int(time.time())
    address = to_checksum_address(payload.address)
    nonce = secrets.token_hex(16)
    message = make_message(address, nonce, get_settings().origin, now)
    with auth_connection() as connection:
        connection.execute(delete(wallet_challenges).where(wallet_challenges.c.expires_at <= now))
        connection.execute(
            insert(wallet_challenges).values(
                nonce=nonce, address=address, message=message, expires_at=now + CHALLENGE_TTL
            )
        )
    response.headers["Cache-Control"] = "no-store"
    return {"nonce": nonce, "message": message}


@router.post("/verify")
def verify(payload: VerifyRequest, request: Request, response: Response) -> dict[str, str]:
    require_origin(request)
    now = int(time.time())
    session_token = secrets.token_urlsafe(32)

    with auth_connection() as connection:
        row = (
            connection.execute(
                select(wallet_challenges)
                .where(wallet_challenges.c.nonce == payload.nonce)
                .with_for_update()
            )
            .mappings()
            .one_or_none()
        )
        if not row or row["expires_at"] <= now:
            raise HTTPException(status_code=401, detail="Challenge expired or already used")
        expected = make_message(
            row["address"], payload.nonce, get_settings().origin, row["expires_at"] - CHALLENGE_TTL
        )
        if row["message"] != expected or not verify_signature(
            expected, payload.signature, row["address"]
        ):
            raise HTTPException(status_code=401, detail="Wallet signature does not match")

        connection.execute(
            delete(wallet_challenges).where(wallet_challenges.c.nonce == payload.nonce)
        )
        connection.execute(delete(wallet_sessions).where(wallet_sessions.c.expires_at <= now))
        if previous := token_hash(request):
            connection.execute(
                delete(wallet_sessions).where(wallet_sessions.c.token_hash == previous)
            )
        connection.execute(
            insert(wallet_sessions).values(
                token_hash=hashlib.sha256(session_token.encode()).hexdigest(),
                address=row["address"],
                expires_at=now + SESSION_TTL,
            )
        )

    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        SESSION_COOKIE,
        session_token,
        max_age=SESSION_TTL,
        httponly=True,
        secure=get_settings().auth_cookie_secure,
        samesite="lax",
        path=COOKIE_PATH,
    )
    return {"address": row["address"]}


@router.get("/session")
def session(request: Request, response: Response) -> dict[str, str | None]:
    response.headers["Cache-Control"] = "no-store"
    current = token_hash(request)
    if not current:
        return {"address": None}
    with auth_connection() as connection:
        address = connection.scalar(
            select(wallet_sessions.c.address).where(
                wallet_sessions.c.token_hash == current,
                wallet_sessions.c.expires_at > int(time.time()),
            )
        )
    return {"address": address}


@router.post("/logout", status_code=204)
def logout(request: Request) -> Response:
    require_origin(request)
    if current := token_hash(request):
        with auth_connection() as connection:
            connection.execute(
                delete(wallet_sessions).where(wallet_sessions.c.token_hash == current)
            )
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(
        SESSION_COOKIE, path=COOKIE_PATH, httponly=True, secure=get_settings().auth_cookie_secure
    )
    return response


def verify_signature(message: str, signature: str, address: str) -> bool:
    try:
        signer = Account.recover_message(encode_defunct(text=message), signature=signature)
    except (ValueError, TypeError, BadSignature):
        return False
    return signer == address
