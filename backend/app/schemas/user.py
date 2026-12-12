from pydantic import BaseModel


class UserProfile(BaseModel):
    id: int
    wallet_address: str
    nickname: str
    email: str | None
    created_at: int
    updated_at: int
