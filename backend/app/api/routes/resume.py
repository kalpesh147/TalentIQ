import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_roles
from app.core.config import settings
from app.core.database import get_db
from app.models.profile import CandidateProfile
from app.models.user import UserRole
from app.schemas.profile import ProfileOut
from app.services.resume_parser import extract_skills, extract_text_from_pdf

router = APIRouter(prefix="/api/profile", tags=["profile"])

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


@router.post(
    "/me/resume",
    response_model=ProfileOut,
    dependencies=[Depends(require_roles(UserRole.CANDIDATE))],
)
async def upload_resume(
    current_user: CurrentUser,
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
) -> CandidateProfile:
    if file.content_type != "application/pdf":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Only PDF resumes are supported right now"
        )

    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File must be under 5 MB")

    try:
        text = extract_text_from_pdf(file_bytes)
    except Exception:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Could not read this PDF file"
        ) from None

    if not text.strip():
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "No readable text found in this PDF (it may be a scanned image)",
        )

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{current_user.id}_{uuid.uuid4().hex[:8]}.pdf"
    file_path = upload_dir / filename
    file_path.write_bytes(file_bytes)

    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = CandidateProfile(user_id=current_user.id)
        db.add(profile)
        await db.flush()

    profile.resume_file_path = str(file_path)
    profile.resume_text = text
    profile.skills = extract_skills(text)
    await db.commit()

    result = await db.execute(
        select(CandidateProfile)
        .where(CandidateProfile.user_id == current_user.id)
    )
    await db.refresh(profile, attribute_names=["certificates", "hackathons"])
    return profile