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
from sqlalchemy import delete, insert, select, update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError

from .db import auth_sessions, get_engine, users, wallet_challenges
from .jwt_session import REFRESH_TTL, decode_token, issue_tokens, require_jwt_key
from .settings import get_settings

router = APIRouter(prefix="/api/auth", tags=["wallet authentication"])
CHALLENGE_TTL = 5 * 60


class ChallengeRequest(BaseModel):
    address: str = Field(pattern=r"^0x[0-9a-fA-F]{40}$")


class VerifyRequest(BaseModel):
    nonce: str = Field(pattern=r"^[0-9a-f]{32}$")
    signature: str = Field(pattern=r"^0x[0-9a-fA-F]{130}$")


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=2048)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(default="", max_length=2048)


class UserProfile(BaseModel):
    id: int
    wallet_address: str
    nickname: str
    email: str | None
    created_at: int
    updated_at: int


class LoginSession(BaseModel):
    address: str | None = None
    user: UserProfile | None = None


class TokenSession(LoginSession):
    access_token: str
    refresh_token: str
    token_type: str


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


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    return token if scheme.lower() == "bearer" else ""


def find_or_create_user(connection, address: str, now: int):
    fields = {
        "wallet_address": address,
        "nickname": f"{address[:6]}…{address[-4:]}",
        "created_at": now,
        "updated_at": now,
    }
    if connection.dialect.name == "sqlite":
        statement = (
            sqlite_insert(users)
            .values(**fields)
            .on_conflict_do_nothing(index_elements=[users.c.wallet_address])
        )
    else:
        statement = (
            mysql_insert(users).values(**fields).on_duplicate_key_update(wallet_address=address)
        )
    connection.execute(statement)
    return (
        connection.execute(select(users).where(users.c.wallet_address == address).with_for_update())
        .mappings()
        .one()
    )


def profile_session(row):
    return {"address": row["wallet_address"], "user": UserProfile.model_validate(dict(row))}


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


@router.post("/verify", response_model=TokenSession)
def verify(payload: VerifyRequest, request: Request, response: Response):
    require_origin(request)
    settings = get_settings()
    require_jwt_key(settings)
    previous = decode_token(bearer_token(request), "access", settings)
    session_id = secrets.token_hex(16)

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
        now = int(time.time())
        if not row or row["expires_at"] <= now:
            raise HTTPException(status_code=401, detail="Challenge expired or already used")
        expected = make_message(
            row["address"], payload.nonce, settings.origin, row["expires_at"] - CHALLENGE_TTL
        )
        if row["message"] != expected or not verify_signature(
            expected, payload.signature, row["address"]
        ):
            raise HTTPException(status_code=401, detail="Wallet signature does not match")

        user = find_or_create_user(connection, row["address"], now)
        connection.execute(
            delete(wallet_challenges).where(wallet_challenges.c.nonce == payload.nonce)
        )
        if previous:
            connection.execute(delete(auth_sessions).where(previous.condition()))
        deadline = now + REFRESH_TTL
        tokens, refresh_hash = issue_tokens(user["id"], session_id, now, deadline, settings)
        connection.execute(
            insert(auth_sessions).values(
                id=session_id, user_id=user["id"], refresh_id_hash=refresh_hash, expires_at=deadline
            )
        )

    response.headers["Cache-Control"] = "no-store"
    return {**profile_session(user), **tokens}


@router.get("/session", response_model=LoginSession)
def session(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    claims = decode_token(bearer_token(request), "access", get_settings())
    if claims is None:
        return LoginSession()
    with auth_connection() as connection:
        user = (
            connection.execute(
                select(users)
                .join(auth_sessions, auth_sessions.c.user_id == users.c.id)
                .where(claims.condition(), auth_sessions.c.expires_at > int(time.time()))
            )
            .mappings()
            .one_or_none()
        )
    return profile_session(user) if user else LoginSession()


@router.post("/refresh", response_model=TokenSession)
def refresh(payload: RefreshRequest, request: Request, response: Response):
    require_origin(request)
    settings = get_settings()
    claims = decode_token(payload.refresh_token, "refresh", settings)
    if claims is None:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    with auth_connection() as connection:
        deadline = connection.scalar(
            select(auth_sessions.c.expires_at).where(claims.refresh_condition()).with_for_update()
        )
        now = int(time.time())
        if deadline is None or deadline <= now:
            raise HTTPException(status_code=401, detail="Refresh token expired or already used")
        user = (
            connection.execute(select(users).where(users.c.id == claims.user_id)).mappings().one()
        )
        tokens, refresh_hash = issue_tokens(
            claims.user_id, claims.session_id, now, deadline, settings
        )
        rotated = connection.execute(
            update(auth_sessions)
            .where(claims.refresh_condition())
            .values(refresh_id_hash=refresh_hash)
        )
        if rotated.rowcount != 1:
            raise HTTPException(status_code=401, detail="Refresh token already used")

    response.headers["Cache-Control"] = "no-store"
    return {**profile_session(user), **tokens}


@router.post("/logout", status_code=204)
def logout(payload: LogoutRequest, request: Request) -> Response:
    require_origin(request)
    settings = get_settings()
    access = decode_token(bearer_token(request), "access", settings)
    refresh_claims = decode_token(payload.refresh_token, "refresh", settings)
    condition = (
        access.condition()
        if access
        else (refresh_claims.refresh_condition() if refresh_claims else None)
    )
    if condition is not None:
        with auth_connection() as connection:
            connection.execute(delete(auth_sessions).where(condition))
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


def verify_signature(message: str, signature: str, address: str) -> bool:
    try:
        signer = Account.recover_message(encode_defunct(text=message), signature=signature)
    except (ValueError, TypeError, BadSignature):
        return False
    return signer == address
