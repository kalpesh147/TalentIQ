"""Profile integrity reports.

Recruiters (and admins) see every candidate's report, including which other
candidates a flag relates to. A candidate sees only their own report, with the
identity of other candidates removed, so they can see and fix what a recruiter
would see.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_roles
from app.api.routes.recruiter_jobs import _load_candidate_profiles
from app.core.database import get_db
from app.models.user import UserRole
from app.services import fraud

recruiter_router = APIRouter(
    prefix="/api/recruiter/integrity",
    tags=["integrity"],
    dependencies=[Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN))],
)
candidate_router = APIRouter(
    prefix="/api/profile/me/integrity",
    tags=["integrity"],
    dependencies=[Depends(require_roles(UserRole.CANDIDATE))],
)


async def _reports(db: AsyncSession) -> tuple[dict, dict]:
    """Return ({user_id: report}, {user_id: profile}) for every candidate."""
    profiles = await _load_candidate_profiles(db)
    views = {p.user_id: fraud.profile_view(p) for p in profiles}
    reports = {}
    for p in profiles:
        others = [v for uid, v in views.items() if uid != p.user_id]
        reports[p.user_id] = fraud.analyze(p, others)
    return reports, {p.user_id: p for p in profiles}


def _with_names(report: dict, profiles: dict) -> dict:
    """Recruiter view: turn related user ids into {user_id, name}."""
    out = dict(report)
    out["flags"] = []
    for f in report["flags"]:
        related = []
        for rid in f["related_user_ids"]:
            try:
                p = profiles.get(uuid.UUID(rid))
            except ValueError:
                p = None
            related.append({"user_id": rid, "name": p.user.full_name if p else "Unknown"})
        out["flags"].append({**f, "related": related})
    return out


@recruiter_router.get("")
async def list_integrity(db: AsyncSession = Depends(get_db)) -> dict:
    reports, profiles = await _reports(db)
    items = [
        {
            "user_id": str(uid),
            "full_name": profiles[uid].user.full_name,
            "headline": profiles[uid].headline,
            "priority": r["priority"],
            "points": r["points"],
            "flag_count": sum(1 for f in r["flags"] if f["severity"] != "info"),
            "top_flags": [f["title"] for f in r["flags"] if f["severity"] != "info"][:3],
        }
        for uid, r in reports.items()
    ]
    items.sort(key=lambda i: (-i["points"], i["full_name"].lower()))
    return {"total": len(items), "items": items}


@recruiter_router.get("/{user_id}")
async def candidate_integrity(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    reports, profiles = await _reports(db)
    if user_id not in reports:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidate not found")
    return _with_names(reports[user_id], profiles)


@candidate_router.get("")
async def my_integrity(current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    reports, _ = await _reports(db)
    report = reports.get(current_user.id)
    if report is None:
        return {"priority": "None", "points": 0, "flags": [], "skipped": ["No profile yet."]}
    return {
        **report,
        "flags": [{**f, "related_user_ids": [], "related": []} for f in report["flags"]],
    }