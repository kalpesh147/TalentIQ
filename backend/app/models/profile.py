import uuid
from datetime import date, datetime

from sqlalchemy import DateTime,ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )

    headline: Mapped[str | None] = mapped_column(String(200))
    bio: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(120))
    portfolio_url: Mapped[str | None] = mapped_column(String(300))

    # Resume
    resume_file_path: Mapped[str | None] = mapped_column(String(500))
    resume_text: Mapped[str | None] = mapped_column(Text)
    skills: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    # GitHub
    github_username: Mapped[str | None] = mapped_column(String(100))
    github_stats: Mapped[dict] = mapped_column(JSONB, default=dict)
    github_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # LinkedIn (pasted export text, since there is no public API)
    linkedin_text: Mapped[str | None] = mapped_column(Text)

    # Summary of finished assessments, refreshed whenever one completes:
    # {"verified_skills": [{"skill", "score"}], "coding_best": int | None, ...}
    verification: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default="{}"
    )

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    certificates: Mapped[list["Certificate"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    hackathons: Mapped[list["Hackathon"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    user: Mapped["User"] = relationship(back_populates="candidate_profile")


class Certificate(Base):
    __tablename__ = "certificates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE")
    )
    name: Mapped[str] = mapped_column(String(200))
    issuer: Mapped[str | None] = mapped_column(String(200))
    credential_url: Mapped[str | None] = mapped_column(String(500))
    issue_date: Mapped[date | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    profile: Mapped["CandidateProfile"] = relationship(back_populates="certificates")


class Hackathon(Base):
    __tablename__ = "hackathons"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE")
    )
    name: Mapped[str] = mapped_column(String(200))
    project_name: Mapped[str | None] = mapped_column(String(200))
    position: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    project_url: Mapped[str | None] = mapped_column(String(500))
    event_date: Mapped[date | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    profile: Mapped["CandidateProfile"] = relationship(back_populates="hackathons")