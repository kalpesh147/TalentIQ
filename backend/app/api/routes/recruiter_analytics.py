"""Hiring analytics for recruiters (admins see every recruiter's jobs)."""

from collections import Counter
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_roles
from app.api.routes.recruiter_jobs import _load_candidate_profiles
from app.core.database import get_db
from app.models.job import Application, JobPosting
from app.models.user import UserRole
from app.services import analytics
from app.services.embeddings import ensure_job_embedding, ensure_profile_embeddings
from app.services.matching import compute_match
from app.services.talent_score import compute_talent_score

router = APIRouter(
    prefix="/api/recruiter/analytics",
    tags=["recruiter-analytics"],
    dependencies=[Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN))],
)

DAYS = 30


@router.get("/overview")
async def overview(current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    job_query = select(JobPosting).order_by(JobPosting.created_at.desc())
    if current_user.role != UserRole.ADMIN:
        job_query = job_query.where(JobPosting.recruiter_id == current_user.id)
    jobs = list((await db.execute(job_query)).scalars().all())
    job_by_id = {j.id: j for j in jobs}

    applications = []
    if jobs:
        applications = list(
            (
                await db.execute(
                    select(Application).where(Application.job_id.in_(list(job_by_id)))
                )
            ).scalars().all()
        )

    profiles = await _load_candidate_profiles(db)
    profile_by_user = {p.user_id: p for p in profiles}
    talents = {p.user_id: compute_talent_score(p) for p in profiles}

    # Match % of each application (the same function the job pages use).
    vectors = await ensure_profile_embeddings(db, profiles) if applications else {}
    job_vectors = {}
    for job in jobs:
        if any(a.job_id == job.id for a in applications):
            job_vectors[job.id] = await ensure_job_embedding(db, job)

    match_by_app = {}
    for a in applications:
        profile = profile_by_user.get(a.candidate_id)
        if profile is None:
            continue
        m = compute_match(
            job_by_id[a.job_id], profile, job_vectors[a.job_id],
            vectors.get(profile.id), talent=talents[profile.user_id],
        )
        match_by_app[a.id] = m["match_percent"]

    per_job = []
    for job in jobs:
        job_apps = [a for a in applications if a.job_id == job.id]
        stages = Counter(a.stage for a in job_apps)
        scores = [match_by_app[a.id] for a in job_apps if a.id in match_by_app]
        per_job.append(
            {
                "job_id": str(job.id),
                "title": job.title,
                "status": job.status,
                "applications": len(job_apps),
                "shortlisted_or_beyond": stages["shortlisted"] + stages["interview"] + stages["offer"],
                "offers": stages["offer"],
                "rejected": stages["rejected"],
                "avg_match": round(sum(scores) / len(scores)) if scores else None,
            }
        )

    all_scores = list(match_by_app.values())
    funnel = analytics.funnel(dict(Counter(a.stage for a in applications)))
    today = datetime.now(timezone.utc).date()

    return {
        "kpis": {
            "open_jobs": sum(1 for j in jobs if j.status == "open"),
            "total_jobs": len(jobs),
            "applications": len(applications),
            "candidates_in_pool": len(profiles),
            "avg_applicant_match": round(sum(all_scores) / len(all_scores)) if all_scores else None,
            "shortlist_rate_pct": funnel["steps"][1]["pct_of_applied"],
        },
        "funnel": funnel,
        "per_job": per_job,
        "skills": analytics.skill_demand_supply(jobs, profiles),
        "score_distribution": analytics.score_distribution([t["label"] for t in talents.values()]),
        "applications_per_day": analytics.daily_counts(
            [a.created_at.astimezone(timezone.utc).date() for a in applications], DAYS, today
        ),
        "days": DAYS,
    }