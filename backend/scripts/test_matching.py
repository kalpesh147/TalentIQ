import asyncio

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal, engine
from app.models.job import JobPosting
from app.models.profile import CandidateProfile
from app.services.embeddings import embed_texts, ensure_profile_embeddings, job_text
from app.services.matching import keyword_only_score, rank_candidates

SAMPLE_JOBS = [
    JobPosting(
        title="AI/ML Engineer",
        description="Build NLP and machine learning models for text analysis and recommendation.",
        required_skills=["python", "machine learning", "nlp"],
        nice_to_have_skills=["pytorch", "docker"],
    ),
    JobPosting(
        title="Full-stack Developer",
        description="Build web applications with a React frontend and a Node.js backend.",
        required_skills=["react", "node.js", "postgresql"],
        nice_to_have_skills=["typescript", "docker"],
    ),
]


async def main():
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(CandidateProfile)
            .join(CandidateProfile.user)
            .options(
                selectinload(CandidateProfile.certificates),
                selectinload(CandidateProfile.hackathons),
                selectinload(CandidateProfile.user),
            )
        )
        profiles = list(result.scalars().all())
        vectors = await ensure_profile_embeddings(db, profiles)

    for job in SAMPLE_JOBS:
        job_vector = (await embed_texts([job_text(job)]))[0]
        ranked = rank_candidates(job, profiles, job_vector, vectors)

        print(f"\n=== {job.title} ===")
        print(f"required: {job.required_skills}  nice: {job.nice_to_have_skills}")
        print(f"{'candidate':<22}{'hybrid':>7}{'keyword':>9}{'cosine':>8}  matched / missing (required)")
        for row in ranked[:6]:
            p = row["profile"]
            name = p.user.full_name[:20]
            kw = keyword_only_score(job, p)
            print(
                f"{name:<22}{row['match_percent']:>6}%{kw:>8}%{row['semantic_cosine']:>8}"
                f"  {row['matched_required']} / {row['missing_required']}"
                + ("  [capped]" if row["capped_no_required_match"] else "")
            )

    await engine.dispose()


asyncio.run(main())