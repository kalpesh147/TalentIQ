import time
import uuid
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, require_roles
from app.core.database import get_db
from app.models.profile import CandidateProfile
from app.models.user import User, UserRole
from app.schemas.profile import CertificateOut, HackathonOut
from app.services.copilot import parse_query
from app.services.talent_score import compute_talent_score

router = APIRouter(
    prefix="/api/recruiter",
    tags=["recruiter"],
    dependencies=[Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN))],
)

_PROFILE_LOAD_OPTIONS = (
    selectinload(CandidateProfile.certificates),
    selectinload(CandidateProfile.hackathons),
    selectinload(CandidateProfile.user),
)

# Copilot searches call the Groq API, so each recruiter gets a small budget.
_COPILOT_WINDOW_SECONDS = 60
_COPILOT_MAX_CALLS = 10
_copilot_calls: dict[uuid.UUID, deque[float]] = defaultdict(deque)


def _check_copilot_rate_limit(user_id: uuid.UUID) -> None:
    now = time.monotonic()
    calls = _copilot_calls[user_id]
    while calls and now - calls[0] > _COPILOT_WINDOW_SECONDS:
        calls.popleft()
    if len(calls) >= _COPILOT_MAX_CALLS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many copilot searches. Wait a moment and try again.",
        )
    calls.append(now)


async def _load_profiles(db: AsyncSession) -> list[CandidateProfile]:
    result = await db.execute(
        select(CandidateProfile)
        .join(User, CandidateProfile.user_id == User.id)
        .where(User.is_active.is_(True), User.role == UserRole.CANDIDATE)
        .options(*_PROFILE_LOAD_OPTIONS)
    )
    return list(result.scalars().all())


def _matches(profile: CandidateProfile, q: str | None, skills: list[str]) -> bool:
    skill_set = {s.lower() for s in (profile.skills or [])}
    if skills and not all(s in skill_set for s in skills):
        return False
    if q:
        haystack = " ".join(
            [
                profile.user.full_name,
                profile.headline or "",
                profile.location or "",
                *(profile.skills or []),
            ]
        ).lower()
        if not all(token in haystack for token in q.lower().split()):
            return False
    return True


def _summary(profile: CandidateProfile, score: dict) -> dict:
    gh = profile.github_stats or {}
    return {
        "user_id": str(profile.user_id),
        "full_name": profile.user.full_name,
        "headline": profile.headline,
        "location": profile.location,
        "overall": score["overall"],
        "label": score["label"],
        "top_skills": (profile.skills or [])[:6],
        "skill_count": len(profile.skills or []),
        "github_repos": gh.get("original_repo_count", 0),
        "github_stars": gh.get("total_stars", 0),
        "hackathon_count": len(profile.hackathons),
        "certificate_count": len(profile.certificates),
        "data_completeness": score["data_completeness"],
        "verified_skills": [
            v["skill"] for v in (profile.verification or {}).get("verified_skills", [])
        ],
    }


@router.get("/candidates")
async def list_candidates(
    q: str | None = Query(default=None, description="Free text: name, headline, location, skills"),
    skill: list[str] = Query(default=[], description="Repeat to require several skills"),
    min_score: int = Query(default=0, ge=0, le=100),
    sort: str = Query(default="score", pattern="^(score|name)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict:
    wanted_skills = [s.strip().lower() for s in skill if s.strip()]

    rows = []
    for profile in await _load_profiles(db):
        if not _matches(profile, q, wanted_skills):
            continue
        score = compute_talent_score(profile)
        if score["overall"] < min_score:
            continue
        rows.append(_summary(profile, score))

    if sort == "name":
        rows.sort(key=lambda r: r["full_name"].lower())
    else:
        rows.sort(key=lambda r: (-r["overall"], r["full_name"].lower()))

    return {"total": len(rows), "items": rows[offset : offset + limit]}


class CopilotRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)


def _searchable_text(profile: CandidateProfile) -> str:
    """Only fields a recruiter can already see on the candidate's detail page."""
    parts = [
        profile.user.full_name,
        profile.headline or "",
        profile.bio or "",
        profile.location or "",
        *(profile.skills or []),
    ]
    for hackathon in profile.hackathons:
        parts += [hackathon.name, hackathon.project_name or "", hackathon.description or ""]
    for certificate in profile.certificates:
        parts += [certificate.name, certificate.issuer or ""]
    return " ".join(parts).lower()


def _passes_copilot_filters(profile: CandidateProfile, filters: dict, overall: int) -> bool:
    skill_set = {s.lower() for s in (profile.skills or [])}

    if any(skill not in skill_set for skill in filters["skills_all"]):
        return False
    if filters["skills_any"] and not (skill_set & set(filters["skills_any"])):
        return False
    if filters["location"] and filters["location"].lower() not in (profile.location or "").lower():
        return False
    if len(profile.hackathons) < filters["min_hackathons"]:
        return False
    if overall < filters["min_score"]:
        return False
    if filters["keywords"]:
        text = _searchable_text(profile)
        if any(keyword not in text for keyword in filters["keywords"]):
            return False
    return True


@router.post("/copilot")
async def copilot_search(
    body: CopilotRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    _check_copilot_rate_limit(current_user.id)

    profiles = await _load_profiles(db)
    known_locations = sorted({p.location for p in profiles if p.location})

    parsed = await parse_query(body.query, known_locations)
    filters = parsed["filters"]
    has_filters = bool(
        filters["skills_all"]
        or filters["skills_any"]
        or filters["location"]
        or filters["min_score"]
        or filters["min_hackathons"]
        or filters["keywords"]
    )

    wanted = filters["skills_all"] + filters["skills_any"]
    rows = []
    for profile in profiles:
        score = compute_talent_score(profile)
        if not _passes_copilot_filters(profile, filters, score["overall"]):
            continue
        summary = _summary(profile, score)
        skill_set = {s.lower() for s in (profile.skills or [])}
        summary["matched_skills"] = [s for s in wanted if s in skill_set]
        rows.append(summary)

    rows.sort(key=lambda r: (-r["overall"], r["full_name"].lower()))

    return {
        "query": body.query,
        "parsed_by": parsed["parsed_by"],
        "filters": filters,
        "has_filters": has_filters,
        "total": len(rows),
        "items": rows[:50],
    }


@router.get("/candidates/{user_id}")
async def get_candidate(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(
        select(CandidateProfile)
        .join(User, CandidateProfile.user_id == User.id)
        .where(
            CandidateProfile.user_id == user_id,
            User.is_active.is_(True),
            User.role == UserRole.CANDIDATE,
        )
        .options(*_PROFILE_LOAD_OPTIONS)
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidate not found")

    return {
        "user": {
            "id": str(profile.user_id),
            "full_name": profile.user.full_name,
            "email": profile.user.email,
        },
        "profile": {
            "headline": profile.headline,
            "bio": profile.bio,
            "location": profile.location,
            "portfolio_url": profile.portfolio_url,
            "skills": profile.skills or [],
            "github_username": profile.github_username,
            "github_stats": profile.github_stats or {},
            "github_synced_at": profile.github_synced_at,
            "certificates": [CertificateOut.model_validate(c) for c in profile.certificates],
            "hackathons": [HackathonOut.model_validate(h) for h in profile.hackathons],
        },
        "score": compute_talent_score(profile),
        "verification": profile.verification or {},
    }