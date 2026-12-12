from pydantic import BaseModel, Field

from app.schemas.user import UserProfile


class ChallengeRequest(BaseModel):
    address: str = Field(pattern=r"^0x[0-9a-fA-F]{40}$")


class VerifyRequest(BaseModel):
    nonce: str = Field(pattern=r"^[0-9a-f]{32}$")
    signature: str = Field(pattern=r"^0x[0-9a-fA-F]{130}$")


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=2048)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(default="", max_length=2048)


class LoginSession(BaseModel):
    address: str | None = None
    user: UserProfile | None = None


class TokenSession(LoginSession):
    access_token: str
    refresh_token: str
    token_type: str
