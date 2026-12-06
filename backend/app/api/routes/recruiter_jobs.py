import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, require_roles
from app.core.database import get_db
from app.models.job import Application, JobPosting
from app.models.profile import CandidateProfile
from app.models.user import User, UserRole
from app.schemas.job import (
    JobIn,
    JobListItem,
    JobOut,
    JobUpdate,
    JobWriteOut,
    StageUpdate,
)
from app.services.embeddings import ensure_job_embedding, ensure_profile_embeddings
from app.services.matching import rank_candidates
from app.services.skills import normalize_skills

router = APIRouter(
    prefix="/api/recruiter/jobs",
    tags=["recruiter-jobs"],
    dependencies=[Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN))],
)


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _prepare_skills(
    required: list[str], nice: list[str]
) -> tuple[list[str], list[str], list[str]]:
    """Normalize both lists. A skill that is required is not repeated as nice-to-have."""
    req, unknown_req = normalize_skills(required)
    nice_norm, unknown_nice = normalize_skills(nice)
    nice_norm = [s for s in nice_norm if s not in req]
    return req, nice_norm, unknown_req + unknown_nice


def _require_some_skill(required: list[str], unknown: list[str]) -> None:
    if required:
        return
    detail = "Add at least one recognised required skill."
    if unknown:
        detail += f" Not recognised: {', '.join(unknown)}."
    raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail)


async def _get_job(db: AsyncSession, job_id: uuid.UUID, user: User) -> JobPosting:
    """Recruiters see only their own jobs. Others get 404, not 403."""
    job = await db.get(JobPosting, job_id)
    if job is None or (user.role != UserRole.ADMIN and job.recruiter_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job


async def _load_candidate_profiles(db: AsyncSession) -> list[CandidateProfile]:
    result = await db.execute(
        select(CandidateProfile)
        .join(User, CandidateProfile.user_id == User.id)
        .where(User.is_active.is_(True), User.role == UserRole.CANDIDATE)
        .options(
            selectinload(CandidateProfile.certificates),
            selectinload(CandidateProfile.hackathons),
            selectinload(CandidateProfile.user),
        )
    )
    return list(result.scalars().all())


@router.post("", response_model=JobWriteOut, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobIn,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> JobWriteOut:
    required, nice, unknown = _prepare_skills(
        payload.required_skills, payload.nice_to_have_skills
    )
    _require_some_skill(required, unknown)

    job = JobPosting(
        recruiter_id=current_user.id,
        title=payload.title,
        description=payload.description,
        required_skills=required,
        nice_to_have_skills=nice,
        experience_level=payload.experience_level,
        location=_blank_to_none(payload.location),
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return JobWriteOut(**JobOut.model_validate(job).model_dump(), unrecognized_skills=unknown)


@router.get("")
async def list_jobs(
    current_user: CurrentUser,
    job_status: str | None = Query(default=None, alias="status", pattern="^(open|closed)$"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    query = (
        select(JobPosting, func.count(Application.id))
        .outerjoin(Application, Application.job_id == JobPosting.id)
        .group_by(JobPosting.id)
        .order_by(JobPosting.created_at.desc())
    )
    if current_user.role != UserRole.ADMIN:
        query = query.where(JobPosting.recruiter_id == current_user.id)
    if job_status:
        query = query.where(JobPosting.status == job_status)

    rows = (await db.execute(query)).all()
    items = [
        JobListItem(**JobOut.model_validate(job).model_dump(), application_count=count)
        for job, count in rows
    ]
    return {"total": len(items), "items": items}


@router.get("/{job_id}", response_model=JobOut)
async def get_job(
    job_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> JobPosting:
    return await _get_job(db, job_id, current_user)


@router.patch("/{job_id}", response_model=JobWriteOut)
async def update_job(
    job_id: uuid.UUID,
    payload: JobUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> JobWriteOut:
    job = await _get_job(db, job_id, current_user)
    data = payload.model_dump(exclude_unset=True)

    unknown: list[str] = []
    if "required_skills" in data or "nice_to_have_skills" in data:
        raw_required = data.get("required_skills")
        raw_nice = data.get("nice_to_have_skills")
        required, nice, unknown = _prepare_skills(
            raw_required if raw_required is not None else job.required_skills,
            raw_nice if raw_nice is not None else job.nice_to_have_skills,
        )
        _require_some_skill(required, unknown)
        job.required_skills = required
        job.nice_to_have_skills = nice

    for field in ("title", "description", "status"):
        if data.get(field) is not None:
            setattr(job, field, data[field])
    for field in ("experience_level", "location"):
        if field in data:
            setattr(job, field, _blank_to_none(data[field]))

    await db.commit()
    await db.refresh(job)
    return JobWriteOut(**JobOut.model_validate(job).model_dump(), unrecognized_skills=unknown)


@router.get("/{job_id}/matches")
async def job_matches(
    job_id: uuid.UUID,
    current_user: CurrentUser,
    applied_only: bool = Query(default=False),
    min_match: int = Query(default=0, ge=0, le=100),
    limit: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    job = await _get_job(db, job_id, current_user)

    profiles = await _load_candidate_profiles(db)
    profile_vectors = await ensure_profile_embeddings(db, profiles)
    job_vector = await ensure_job_embedding(db, job)
    ranked = rank_candidates(job, profiles, job_vector, profile_vectors)

    applications = (
        await db.execute(select(Application).where(Application.job_id == job.id))
    ).scalars().all()
    by_candidate = {a.candidate_id: a for a in applications}

    items = []
    for row in ranked:
        profile = row["profile"]
        application = by_candidate.get(profile.user_id)
        if applied_only and application is None:
            continue
        if row["match_percent"] < min_match:
            continue
        items.append(
            {
                "user_id": str(profile.user_id),
                "full_name": profile.user.full_name,
                "headline": profile.headline,
                "location": profile.location,
                "match_percent": row["match_percent"],
                "matched_required": row["matched_required"],
                "missing_required": row["missing_required"],
                "implied_required": row["implied_required"],
                "matched_nice": row["matched_nice"],
                "missing_nice": row["missing_nice"],
                "semantic_cosine": row["semantic_cosine"],
                "talent_label": row["talent_label"],
                "capped_no_required_match": row["capped_no_required_match"],
                "applied": application is not None,
                "application_id": str(application.id) if application else None,
                "stage": application.stage if application else None,
            }
        )

    return {
        "job": JobOut.model_validate(job),
        "total": len(items),
        "items": items[:limit],
    }


@router.patch("/{job_id}/applications/{application_id}")
async def update_application_stage(
    job_id: uuid.UUID,
    application_id: uuid.UUID,
    body: StageUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    job = await _get_job(db, job_id, current_user)
    application = await db.get(Application, application_id)
    if application is None or application.job_id != job.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")

    application.stage = body.stage
    await db.commit()
    return {"id": str(application.id), "stage": application.stage}