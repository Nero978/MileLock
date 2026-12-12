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
