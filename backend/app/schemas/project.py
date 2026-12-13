from typing import Annotated, Literal

from pydantic import BaseModel, Field


class ProjectProfileBody(BaseModel):
    name: str = Field(default="", max_length=120)
    brief: str = Field(default="", max_length=8_000)
    requirements: str = Field(default="", max_length=16_000)


ProjectStatus = Literal["pending", "in_progress", "disputed", "completed"]
ProjectRole = Literal["client", "freelancer", "arbitrator", "viewer"]


class ProjectParticipant(BaseModel):
    wallet_address: str
    nickname: str | None


class ProjectProfile(ProjectProfileBody):
    chain_id: int
    registry_address: str
    project_id: int
    created_at: int
    updated_at: int
    participants: dict[ProjectRole, ProjectParticipant] = Field(default_factory=dict)


class ProjectListItem(BaseModel):
    project_id: str
    client: str
    freelancer: str
    arbitrator: str
    accepted: bool
    status: ProjectStatus
    milestone_count: str
    role: ProjectRole
    name: str


class ProjectListResponse(BaseModel):
    projects: list[ProjectListItem]
    next: str | None


class ProjectProfilesBatchRequest(BaseModel):
    project_ids: list[Annotated[int, Field(gt=0, lt=2**256)]] = Field(min_length=1, max_length=50)


class ProjectProfileName(BaseModel):
    project_id: str
    name: str


class ProjectProfilesBatchResponse(BaseModel):
    profiles: list[ProjectProfileName]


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
