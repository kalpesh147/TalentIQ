import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ExperienceLevel = Literal["intern", "entry", "mid", "senior"]
JobStatus = Literal["open", "closed"]
# Must match APPLICATION_STAGES in app/models/job.py
ApplicationStage = Literal["applied", "shortlisted", "interview", "offer", "rejected"]


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class JobIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=20, max_length=5000)
    required_skills: list[str] = Field(default_factory=list, max_length=20)
    nice_to_have_skills: list[str] = Field(default_factory=list, max_length=20)
    experience_level: ExperienceLevel | None = None
    location: str | None = Field(default=None, max_length=120)

    _strip_text = field_validator("title", "description", mode="before")(_strip)


class JobUpdate(BaseModel):
    """PATCH-style: send only what changed."""

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=20, max_length=5000)
    required_skills: list[str] | None = Field(default=None, max_length=20)
    nice_to_have_skills: list[str] | None = Field(default=None, max_length=20)
    experience_level: ExperienceLevel | None = None
    location: str | None = Field(default=None, max_length=120)
    status: JobStatus | None = None

    _strip_text = field_validator("title", "description", mode="before")(_strip)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    recruiter_id: uuid.UUID
    title: str
    description: str
    required_skills: list[str]
    nice_to_have_skills: list[str]
    experience_level: str | None
    location: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class JobWriteOut(JobOut):
    """Returned by create and update: also lists skills that were not recognised."""

    unrecognized_skills: list[str] = Field(default_factory=list)


class JobListItem(JobOut):
    application_count: int


class StageUpdate(BaseModel):
    stage: ApplicationStage