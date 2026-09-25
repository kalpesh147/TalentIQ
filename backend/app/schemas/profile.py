import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class CertificateIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    issuer: str | None = Field(default=None, max_length=200)
    credential_url: str | None = Field(default=None, max_length=500)
    issue_date: date | None = None


class CertificateOut(CertificateIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    created_at: datetime


class HackathonIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    project_name: str | None = Field(default=None, max_length=200)
    position: str | None = Field(default=None, max_length=100)
    description: str | None = None
    project_url: str | None = Field(default=None, max_length=500)
    event_date: date | None = None


class HackathonOut(HackathonIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    created_at: datetime


class ProfileUpdate(BaseModel):
    """All fields optional: a PATCH-style update, send only what changed."""

    headline: str | None = Field(default=None, max_length=200)
    bio: str | None = None
    location: str | None = Field(default=None, max_length=120)
    portfolio_url: str | None = Field(default=None, max_length=300)
    github_username: str | None = Field(default=None, max_length=100)
    linkedin_text: str | None = None


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    headline: str | None
    bio: str | None
    location: str | None
    portfolio_url: str | None
    resume_file_path: str | None
    skills: list[str]
    github_username: str | None
    github_stats: dict
    github_synced_at: datetime | None
    linkedin_text: str | None
    created_at: datetime
    updated_at: datetime
    certificates: list[CertificateOut]
    hackathons: list[HackathonOut]