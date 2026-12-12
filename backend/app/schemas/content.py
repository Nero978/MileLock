from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.utils.content_hash import CONTENT_KINDS


class ContentPayload(BaseModel):
    kind: str
    fields: dict[str, Any] = Field(default_factory=dict)

    @field_validator("kind")
    @classmethod
    def validate_kind(cls, value: str) -> str:
        if value not in CONTENT_KINDS:
            raise ValueError(f"Unsupported content kind: {value}")
        return value


class ContentDraftRequest(ContentPayload):
    chain_id: int
    contract_address: str = Field(min_length=42, max_length=42)
    subject_key: str = Field(min_length=1, max_length=128)


class TermContext(BaseModel):
    registry: str = Field(pattern=r"^0x[0-9a-fA-F]{40}$")
    project_id: int = Field(gt=0, lt=2**256)


class ActivityContext(TermContext):
    milestone_id: int = Field(gt=0, lt=2**256)


class ContentConfirmRequest(BaseModel):
    activity: ActivityContext | None = None
    terms: TermContext | None = None
    chain_id: int
    contract_address: str = Field(min_length=42, max_length=42)
    tx_hash: str = Field(min_length=66, max_length=66)


class ContentHashOnlyRequest(BaseModel):
    kind: str
    chain_id: int
    contract_address: str = Field(min_length=42, max_length=42)
    subject_key: str = Field(min_length=1, max_length=128)
    content_hash: str = Field(min_length=66, max_length=66)
    tx_hash: str | None = Field(default=None, min_length=66, max_length=66)

    @field_validator("kind")
    @classmethod
    def validate_kind(cls, value: str) -> str:
        if value not in CONTENT_KINDS:
            raise ValueError(f"Unsupported content kind: {value}")
        return value

    @field_validator("content_hash", "tx_hash")
    @classmethod
    def validate_hex(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("0x") or len(value) != 66:
            raise ValueError("Expected 0x-prefixed 32-byte hex")
        int(value, 16)
        return value.lower()


class ContentVersion(BaseModel):
    id: int
    kind: str
    chain_id: int
    contract_address: str
    subject_key: str
    version_no: int
    status: str
    payload: dict[str, Any] | None
    content_hash: str
    tx_hash: str | None
    created_by: str
    created_at: int
    confirmed_at: int | None


class ContentHashResponse(BaseModel):
    kind: str
    content_hash: str
    values: list[str]


class BoundTerms(BaseModel):
    milestone_id: str
    proposal_id: str
    base_version: str
    amount: str
    due_at: str
    content: ContentVersion


class BoundActivity(BaseModel):
    content: ContentVersion
    chain_digest: str | None
    client_share: str | None
    freelancer_share: str | None
