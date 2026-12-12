from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator


class UserProfile(BaseModel):
    id: int
    wallet_address: str
    nickname: str
    email: str | None
    email_verified_at: int | None = None
    created_at: int
    updated_at: int


class NicknameUpdate(BaseModel):
    nickname: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=2, max_length=32, pattern=r"^[^\x00-\x1f\x7f]+$"
        ),
    ]


class EmailRequest(BaseModel):
    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            to_lower=True,
            max_length=254,
            pattern=r"^[a-zA-Z0-9_+.-]{1,64}@[a-zA-Z0-9-]+(\.[a-zA-Z0-9-]+)+$",
        ),
    ]

    @field_validator("email")
    @classmethod
    def validate_email(cls, email: str) -> str:
        local, domain = email.split("@")
        if (
            local.startswith(".")
            or local.endswith(".")
            or ".." in local
            or any(
                part.startswith("-") or part.endswith("-") or len(part) > 63
                for part in domain.split(".")
            )
        ):
            raise ValueError("Invalid email address")
        return email


class EmailVerify(EmailRequest):
    code: str = Field(pattern=r"^[0-9]{6}$")
    signature: str | None = Field(default=None, pattern=r"^0x[0-9a-fA-F]{130}$")
