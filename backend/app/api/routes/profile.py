import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, require_roles
from app.core.database import get_db
from app.models.profile import CandidateProfile, Certificate, Hackathon
from app.models.user import UserRole
from app.schemas.profile import (
    CertificateIn,
    CertificateOut,
    HackathonIn,
    HackathonOut,
    ProfileOut,
    ProfileUpdate,
)

router = APIRouter(prefix="/api/profile", tags=["profile"])

CandidateOnly = Depends(require_roles(UserRole.CANDIDATE))


async def _get_or_create_profile(
    db: AsyncSession, user_id: uuid.UUID
) -> CandidateProfile:
    result = await db.execute(
        select(CandidateProfile)
        .options(
            selectinload(CandidateProfile.certificates),
            selectinload(CandidateProfile.hackathons),
        )
        .where(CandidateProfile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    if profile is not None:
        return profile

    profile = CandidateProfile(user_id=user_id)
    db.add(profile)
    await db.commit()
    # Re-fetch with the relationships loaded so certificates/hackathons don't 500.
    return await _get_or_create_profile(db, user_id)


@router.get("/me", response_model=ProfileOut, dependencies=[CandidateOnly])
async def get_my_profile(
    current_user: CurrentUser, db: AsyncSession = Depends(get_db)
) -> CandidateProfile:
    return await _get_or_create_profile(db, current_user.id)


@router.patch("/me", response_model=ProfileOut, dependencies=[CandidateOnly])
async def update_my_profile(
    payload: ProfileUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> CandidateProfile:
    profile = await _get_or_create_profile(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await db.commit()
    return await _get_or_create_profile(db, current_user.id)


@router.post(
    "/me/certificates",
    response_model=CertificateOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[CandidateOnly],
)
async def add_certificate(
    payload: CertificateIn,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> Certificate:
    profile = await _get_or_create_profile(db, current_user.id)
    cert = Certificate(profile_id=profile.id, **payload.model_dump())
    db.add(cert)
    await db.commit()
    await db.refresh(cert)
    return cert


@router.delete(
    "/me/certificates/{certificate_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[CandidateOnly],
)
async def delete_certificate(
    certificate_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> None:
    profile = await _get_or_create_profile(db, current_user.id)
    result = await db.execute(
        select(Certificate).where(
            Certificate.id == certificate_id, Certificate.profile_id == profile.id
        )
    )
    cert = result.scalar_one_or_none()
    if cert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Certificate not found")
    await db.delete(cert)
    await db.commit()


@router.post(
    "/me/hackathons",
    response_model=HackathonOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[CandidateOnly],
)
async def add_hackathon(
    payload: HackathonIn,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> Hackathon:
    profile = await _get_or_create_profile(db, current_user.id)
    hackathon = Hackathon(profile_id=profile.id, **payload.model_dump())
    db.add(hackathon)
    await db.commit()
    await db.refresh(hackathon)
    return hackathon


@router.delete(
    "/me/hackathons/{hackathon_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[CandidateOnly],
)
async def delete_hackathon(
    hackathon_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> None:
    profile = await _get_or_create_profile(db, current_user.id)
    result = await db.execute(
        select(Hackathon).where(
            Hackathon.id == hackathon_id, Hackathon.profile_id == profile.id
        )
    )
    hackathon = result.scalar_one_or_none()
    if hackathon is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hackathon not found")
    await db.delete(hackathon)
    await db.commit()