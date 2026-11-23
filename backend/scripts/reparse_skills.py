"""Re-extract skills from stored resume text after the skill list changes.

Run from the backend folder:  python -m scripts.reparse_skills
"""

import asyncio

from sqlalchemy import select

from app.core.database import AsyncSessionLocal, engine
from app.models.profile import CandidateProfile
from app.services.resume_parser import extract_skills


async def main() -> None:
    changed = 0
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(CandidateProfile).where(CandidateProfile.resume_text.is_not(None))
            )
            for profile in result.scalars().all():
                if profile.resume_text.startswith("Demo resume for"):
                    continue  # seeded demo accounts have no real resume

                old = list(profile.skills or [])
                new = extract_skills(profile.resume_text)
                if new == old:
                    continue

                profile.skills = new
                changed += 1
                added = sorted(set(new) - set(old))
                removed = sorted(set(old) - set(new))
                print(f"{profile.user_id}  added: {added or '-'}  removed: {removed or '-'}")

            await db.commit()
        print(f"\nDone. {changed} profile(s) updated.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())