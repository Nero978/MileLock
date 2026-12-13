from typing import Literal

from pydantic import BaseModel, Field


class ProjectProfileBody(BaseModel):
    name: str = Field(default="", max_length=120)
    brief: str = Field(default="", max_length=8_000)
    requirements: str = Field(default="", max_length=16_000)


class ProjectProfile(ProjectProfileBody):
    chain_id: int
    registry_address: str
    project_id: int
    created_at: int
    updated_at: int


class TimelineContent(BaseModel):
    kind: str
    fields: dict[str, str]


class TimelineEvent(BaseModel):
    tx_hash: str
    log_index: int
    block_number: int
    block_time: int
    milestone_id: str | None
    proposal_id: str | None
    kind: str
    actor: str | None
    details: dict[str, str | bool]
    content: TimelineContent | None


class TimelinePage(BaseModel):
    items: list[TimelineEvent]
    next_cursor: str | None
    indexed_through: int | None
    sync_state: Literal["unconfigured", "running", "idle", "partial", "failed"]
    retry_in: int
