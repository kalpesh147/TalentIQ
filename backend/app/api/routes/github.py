from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_roles
from app.core.config import settings
from app.core.database import get_db
from app.models.profile import CandidateProfile
from app.models.user import UserRole
from app.schemas.profile import ProfileOut
from app.services.github_service import GitHubProfileError, fetch_github_stats

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.post(
    "/me/github/sync",
    response_model=ProfileOut,
    dependencies=[Depends(require_roles(UserRole.CANDIDATE))],
)
async def sync_github(
    current_user: CurrentUser, db: AsyncSession = Depends(get_db)
) -> CandidateProfile:
    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if profile is None or not profile.github_username:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Set a GitHub username on your profile before syncing",
        )

    try:
        stats = await fetch_github_stats(profile.github_username, settings.github_token)
    except GitHubProfileError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from None

    profile.github_stats = stats
    profile.github_synced_at = datetime.now(timezone.utc)
    await db.commit()

    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    await db.refresh(profile, attribute_names=["certificates", "hackathons"])
    return profile