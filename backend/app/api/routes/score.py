from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, require_roles
from app.core.database import get_db
from app.models.profile import CandidateProfile
from app.models.user import UserRole
from app.services.talent_score import compute_talent_score

router = APIRouter(prefix="/api/score", tags=["score"])


@router.get("/me", dependencies=[Depends(require_roles(UserRole.CANDIDATE))])
async def get_my_score(
    current_user: CurrentUser, db: AsyncSession = Depends(get_db)
) -> dict:
    result = await db.execute(
        select(CandidateProfile)
        .options(
            selectinload(CandidateProfile.certificates),
            selectinload(CandidateProfile.hackathons),
        )
        .where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = CandidateProfile(user_id=current_user.id)
        profile.certificates = []
        profile.hackathons = []
    return compute_talent_score(profile)