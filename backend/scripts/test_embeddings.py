import asyncio

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal, engine
from app.models.profile import CandidateProfile
from app.services.embeddings import embed_texts, ensure_profile_embeddings


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return dot / (na * nb)


async def main():
    job, close, far = await embed_texts(
        [
            "Image processing engineer. Skills: opencv, python",
            "Built a computer vision project that detects objects in video",
            "Cooking recipes and restaurant reviews",
        ]
    )
    print("job vs related  :", round(cosine(job, close), 3))
    print("job vs unrelated:", round(cosine(job, far), 3))

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(CandidateProfile).options(
                selectinload(CandidateProfile.certificates),
                selectinload(CandidateProfile.hackathons),
            )
        )
        profiles = list(result.scalars().all())
        vectors = await ensure_profile_embeddings(db, profiles)
        print(f"embedded {len(vectors)} profiles (first run embeds, second run reuses)")
    await engine.dispose()


asyncio.run(main())