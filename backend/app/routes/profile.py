import hmac
import secrets
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.models import auth_sessions, users
from app.models import email_verifications as codes
from app.routes.auth.dependencies import require_access_claims
from app.routes.auth.service import auth_connection, verify_signature
from app.schemas.user import EmailRequest, EmailVerify, NicknameUpdate, UserProfile
from app.utils.jwt_session import SessionClaims, require_jwt_key
from app.utils.resend import send_code

router = APIRouter(prefix="/users/me", tags=["users"])
Claims = Annotated[SessionClaims, Depends(require_access_claims)]
CODE_TTL = 300
COOLDOWN = 60
MAX_ATTEMPTS = 5


def current_user(connection, claims: SessionClaims):
    row = (
        connection.execute(
            select(users)
            .join(auth_sessions)
            .where(claims.condition(), auth_sessions.c.expires_at > int(time.time()))
            .with_for_update()
        )
        .mappings()
        .one_or_none()
    )
    if not row:
        raise HTTPException(401, "Authentication required")
    return row


def digest(claims: SessionClaims, nonce: str, email: str, code: str) -> str:
    key = require_jwt_key(get_settings()).encode()
    data = f"email:{claims.session_id}:{nonce}:{email}:{code}".encode()
    return hmac.digest(key, data, "sha256").hex()


def change_message(user, email: str, nonce: str) -> str | None:
    if user["email_verified_at"] is None:
        return None
    return (
        f"MileLock ({get_settings().origin})\nChange my verified email to {email}.\n"
        f"Wallet: {user['wallet_address']}\nNonce: {nonce}"
    )


@router.patch("", response_model=UserProfile)
def update_nickname(payload: NicknameUpdate, claims: Claims, response: Response):
    response.headers["Cache-Control"] = "no-store"
    with auth_connection() as connection:
        user = current_user(connection, claims)
        values = {"nickname": payload.nickname, "updated_at": int(time.time())}
        connection.execute(update(users).where(users.c.id == claims.user_id).values(**values))
        return {**user, **values}


@router.post("/email/code")
def request_email_code(payload: EmailRequest, claims: Claims, response: Response):
    response.headers["Cache-Control"] = "no-store"
    nonce = secrets.token_hex(16)
    code = f"{secrets.randbelow(1000000):06d}"
    owner = codes.c.user_id == claims.user_id
    with auth_connection() as connection:
        user = current_user(connection, claims)
        now = int(time.time())
        last = connection.scalar(select(codes.c.sent_at).where(owner).with_for_update())
        if last is not None and now - last < COOLDOWN:
            raise HTTPException(
                429,
                "Wait before requesting another code",
                headers={"Retry-After": str(COOLDOWN - (now - last))},
            )
        connection.execute(delete(codes).where(owner))
        connection.execute(
            insert(codes).values(
                user_id=claims.user_id,
                email=payload.email,
                nonce=nonce,
                code_hash=digest(claims, nonce, payload.email, code),
                attempts=0,
                sent_at=now,
            )
        )
        message = change_message(user, payload.email, nonce)
    try:
        send_code(payload.email, code, get_settings())
    except HTTPException:
        with auth_connection() as connection:
            connection.execute(delete(codes).where(owner, codes.c.nonce == nonce))
        raise
    return {"message": message, "retry_after": COOLDOWN}


@router.post("/email/verify", response_model=UserProfile)
def verify_email(payload: EmailVerify, claims: Claims, response: Response):
    response.headers["Cache-Control"] = "no-store"
    owner = codes.c.user_id == claims.user_id
    with auth_connection() as connection:
        user = current_user(connection, claims)
        row = (
            connection.execute(select(codes).where(owner).with_for_update())
            .mappings()
            .one_or_none()
        )
        now = int(time.time())
        if not row or row["attempts"] >= MAX_ATTEMPTS or row["sent_at"] + CODE_TTL <= now:
            raise HTTPException(400, "Invalid or expired code")
        expected = digest(claims, row["nonce"], payload.email, payload.code)
        if not hmac.compare_digest(row["code_hash"], expected):
            connection.execute(update(codes).where(owner).values(attempts=codes.c.attempts + 1))
        else:
            message = change_message(user, payload.email, row["nonce"])
            if message and (
                not payload.signature
                or not verify_signature(message, payload.signature, user["wallet_address"])
            ):
                raise HTTPException(403, "Wallet signature required")
            values = {
                "email": payload.email,
                "email_normalized": payload.email,
                "email_verified_at": now,
                "updated_at": now,
            }
            try:
                connection.execute(
                    update(users).where(users.c.id == claims.user_id).values(**values)
                )
            except IntegrityError:
                raise HTTPException(409, "Email already verified by another account") from None
            # Retain the send timestamp for the cooldown, but invalidate the code immediately.
            connection.execute(
                update(codes).where(owner).values(attempts=MAX_ATTEMPTS, code_hash="", email="")
            )
            return {**user, **values}
    # Commit the failed attempt before reporting the failure.
    raise HTTPException(400, "Invalid or expired code")
