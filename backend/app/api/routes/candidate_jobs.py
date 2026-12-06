"""Candidate side of jobs: browse open jobs with a personal match, apply, track."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, require_roles
from app.core.database import get_db
from app.models.job import Application, JobPosting
from app.models.profile import CandidateProfile
from app.models.user import UserRole
from app.services.embeddings import ensure_job_embedding, ensure_profile_embeddings
from app.services.matching import compute_match
from app.services.talent_score import compute_talent_score

router = APIRouter(
    prefix="/api/candidate/jobs",
    tags=["candidate-jobs"],
    dependencies=[Depends(require_roles(UserRole.CANDIDATE))],
)


async def _my_profile(db: AsyncSession, user_id: uuid.UUID) -> CandidateProfile:
    result = await db.execute(
        select(CandidateProfile)
        .where(CandidateProfile.user_id == user_id)
        .options(
            selectinload(CandidateProfile.certificates),
            selectinload(CandidateProfile.hackathons),
            selectinload(CandidateProfile.user),
        )
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Fill in your profile first so we can match you."
        )
    return profile


def _job_dict(job: JobPosting) -> dict:
    return {
        "id": str(job.id),
        "title": job.title,
        "description": job.description,
        "required_skills": job.required_skills,
        "nice_to_have_skills": job.nice_to_have_skills,
        "experience_level": job.experience_level,
        "location": job.location,
        "status": job.status,
        "created_at": job.created_at,
    }


def _match_dict(m: dict) -> dict:
    return {
        "match_percent": m["match_percent"],
        "matched_required": m["matched_required"],
        "missing_required": m["missing_required"],
        "implied_required": m["implied_required"],
        "matched_nice": m["matched_nice"],
        "missing_nice": m["missing_nice"],
        "capped_no_required_match": m["capped_no_required_match"],
    }


async def _score(db: AsyncSession, profile: CandidateProfile, jobs: list[JobPosting]) -> list[dict]:
    talent = compute_talent_score(profile)
    vectors = await ensure_profile_embeddings(db, [profile])
    profile_vector = vectors.get(profile.id)
    out = []
    for job in jobs:
        job_vector = await ensure_job_embedding(db, job)
        out.append(compute_match(job, profile, job_vector, profile_vector, talent=talent))
    return out


async def _applications_by_job(db: AsyncSession, user_id: uuid.UUID) -> dict:
    rows = (
        await db.execute(select(Application).where(Application.candidate_id == user_id))
    ).scalars().all()
    return {a.job_id: a for a in rows}


@router.get("")
async def browse_jobs(current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    profile = await _my_profile(db, current_user.id)
    jobs = (
        await db.execute(
            select(JobPosting).where(JobPosting.status == "open").order_by(JobPosting.created_at.desc())
        )
    ).scalars().all()
    matches = await _score(db, profile, list(jobs))
    applied = await _applications_by_job(db, current_user.id)

    items = []
    for job, m in zip(jobs, matches, strict=True):
        app = applied.get(job.id)
        items.append(
            {
                **_job_dict(job),
                **_match_dict(m),
                "applied": app is not None,
                "stage": app.stage if app else None,
            }
        )
    items.sort(key=lambda i: -i["match_percent"])
    return {"total": len(items), "items": items}


# Must be declared before "/{job_id}" so "applications" is not parsed as a UUID.
@router.get("/applications/mine")
async def my_applications(current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    rows = (
        await db.execute(
            select(Application, JobPosting)
            .join(JobPosting, Application.job_id == JobPosting.id)
            .where(Application.candidate_id == current_user.id)
            .order_by(Application.created_at.desc())
        )
    ).all()
    items = [
        {
            "application_id": str(a.id),
            "stage": a.stage,
            "applied_at": a.created_at,
            "job_id": str(j.id),
            "title": j.title,
            "location": j.location,
            "job_status": j.status,
            "required_skills": j.required_skills,
        }
        for a, j in rows
    ]
    return {"total": len(items), "items": items}


@router.get("/{job_id}")
async def job_detail(job_id: uuid.UUID, current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    job = await db.get(JobPosting, job_id)
    if job is None or job.status != "open":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    profile = await _my_profile(db, current_user.id)
    (m,) = await _score(db, profile, [job])
    app = (await _applications_by_job(db, current_user.id)).get(job.id)
    return {
        **_job_dict(job),
        **_match_dict(m),
        "applied": app is not None,
        "stage": app.stage if app else None,
    }


@router.post("/{job_id}/apply", status_code=status.HTTP_201_CREATED)
async def apply(job_id: uuid.UUID, current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    job = await db.get(JobPosting, job_id)
    if job is None or job.status != "open":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found or no longer open")
    application = Application(job_id=job.id, candidate_id=current_user.id)
    db.add(application)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You already applied to this job") from None
    await db.refresh(application)
    return {"application_id": str(application.id), "stage": application.stage}