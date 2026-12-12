from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from app.models import users
from app.routes.auth.dependencies import require_access_claims
from app.routes.auth.service import auth_connection
from app.utils.jwt_session import SessionClaims

router = APIRouter(prefix="/users", tags=["users"])


class UserSearch(BaseModel):
    query: str = Field(max_length=254)


class UserCandidate(BaseModel):
    nickname: str
    wallet_address: str


@router.post("/search", response_model=list[UserCandidate])
def search_users(
    payload: UserSearch,
    response: Response,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
):
    response.headers["Cache-Control"] = "no-store"
    query = payload.query.strip().lower()
    if len(query) < 2:
        return []

    nickname = func.lower(users.c.nickname)
    address = func.lower(users.c.wallet_address)
    # Only a complete email can match. Never include emails in the results.
    exact = or_(
        (users.c.email_verified_at.is_not(None) & (users.c.email_normalized == query)),
        address == query,
        nickname == query,
    )
    statement = (
        select(users.c.nickname, users.c.wallet_address)
        .where(
            users.c.id != claims.user_id,
            or_(
                exact,
                nickname.contains(query, autoescape=True),
                address.contains(query, autoescape=True),
            ),
        )
        .order_by(exact.desc(), users.c.nickname, users.c.id)
        .limit(8)
    )
    with auth_connection() as connection:
        return connection.execute(statement).mappings().all()
