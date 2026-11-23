"""Create, refresh or remove sample candidate accounts for demoing the recruiter side.

Run from the backend folder:
    python -m scripts.seed_demo_candidates           # create new, refresh existing
    python -m scripts.seed_demo_candidates --reset   # delete all demo accounts

All demo accounts use the emails demo.<name>@example.com and share one dev
password. The data is invented: GitHub numbers are NOT fetched from GitHub, so
do not click "Sync GitHub" on these accounts.
"""

import asyncio
import sys
from datetime import date, datetime, timezone

from sqlalchemy import delete, select

from app.core.database import AsyncSessionLocal, engine
from app.core.security import hash_password
from app.models.profile import CandidateProfile, Certificate, Hackathon
from app.models.user import User, UserRole

DEMO_PASSWORD = "Demo@1234"
EMAIL_PATTERN = "demo.%@example.com"


def gh(repos, stars, forks, followers, langs, age_days):
    return {
        "username": "demo-account",
        "public_repos": repos + 1,
        "original_repo_count": repos,
        "forked_repo_count": 1,
        "total_stars": stars,
        "total_forks_received": forks,
        "followers": followers,
        "following": 5,
        "top_languages": langs,
        "account_age_days": age_days,
    }


CANDIDATES = [
    {
        "email": "demo.aarav@example.com",
        "name": "Aarav Mehta",
        "headline": "ML engineer, NLP, computer vision and GenAI",
        "location": "Pune, India",
        "skills": ["python", "pytorch", "tensorflow", "nlp", "deep learning",
                   "scikit-learn", "opencv", "pandas", "numpy", "docker", "git",
                   "fastapi", "algorithms", "data structures",
                   "generative ai", "llm", "hugging face", "rag", "open source"],
        "github": gh(18, 64, 21, 48, ["Python", "Jupyter Notebook", "C++"], 1650),
        "hackathons": [
            ("Smart India Hackathon", "VisionGuard", "Winner", "https://github.com/demo/visionguard"),
            ("HackWithInfy", "DocSense", "Finalist", "https://github.com/demo/docsense"),
            ("Google Solution Challenge", "CropScan", "Top 10", "https://github.com/demo/cropscan"),
        ],
        "certs": [("TensorFlow Developer Certificate", "Google"),
                  ("Deep Learning Specialization", "Coursera"),
                  ("AWS Cloud Practitioner", "Amazon Web Services")],
    },
    {
        "email": "demo.diya@example.com",
        "name": "Diya Nair",
        "headline": "Full-stack developer, React and Node.js, building LLM apps",
        "location": "Bengaluru, India",
        "skills": ["javascript", "typescript", "react", "next.js", "node.js",
                   "express", "mongodb", "postgresql", "tailwind", "git",
                   "rest api", "docker", "html", "css",
                   "generative ai", "llm", "langchain", "prompt engineering"],
        "github": gh(14, 31, 9, 27, ["TypeScript", "JavaScript", "CSS"], 1300),
        "hackathons": [
            ("Smart India Hackathon", "CampusConnect", "Finalist", "https://github.com/demo/campusconnect"),
            ("ETHIndia", "SplitChain", "Participant", "https://github.com/demo/splitchain"),
        ],
        "certs": [("Meta Front-End Developer", "Coursera"), ("MongoDB Associate Developer", "MongoDB")],
    },
    {
        "email": "demo.rohan@example.com",
        "name": "Rohan Kulkarni",
        "headline": "Backend engineer, Python and cloud",
        "location": "Mumbai, India",
        "skills": ["python", "django", "fastapi", "postgresql", "redis", "docker",
                   "kubernetes", "aws", "git", "linux", "rest api", "system design",
                   "open source"],
        "github": gh(11, 12, 4, 15, ["Python", "Go", "Shell"], 1900),
        "hackathons": [("Hack the Mountains", "QueueFlow", "2nd Runner Up", "https://github.com/demo/queueflow")],
        "certs": [("AWS Solutions Architect Associate", "Amazon Web Services"),
                  ("Certified Kubernetes Application Developer", "CNCF")],
    },
    {
        "email": "demo.ishita@example.com",
        "name": "Ishita Verma",
        "headline": "IoT and embedded systems developer",
        "location": "Pune, India",
        "skills": ["python", "c++", "arduino", "raspberry pi", "iot", "opencv",
                   "git", "linux", "algorithms"],
        "github": gh(9, 7, 2, 11, ["C++", "Python", "C"], 980),
        "hackathons": [
            ("Smart India Hackathon", "SmartGrid Monitor", "Winner", "https://github.com/demo/smartgrid"),
            ("Texas Instruments Design Contest", "SafeHelm", "Finalist", None),
        ],
        "certs": [("Embedded Systems Essentials", "Arm Education")],
    },
    {
        "email": "demo.kabir@example.com",
        "name": "Kabir Shah",
        "headline": "Data analyst, aspiring data scientist",
        "location": "Delhi, India",
        "skills": ["python", "pandas", "numpy", "scikit-learn", "machine learning",
                   "mysql", "git", "generative ai", "prompt engineering"],
        "github": gh(6, 2, 0, 4, ["Jupyter Notebook", "Python"], 600),
        "hackathons": [("Analytics Vidhya DataHack", "ChurnPredictor", "Participant", "https://github.com/demo/churn")],
        "certs": [("Google Data Analytics", "Coursera")],
    },
    {
        "email": "demo.sneha@example.com",
        "name": "Sneha Joshi",
        "headline": "Android and Flutter developer",
        "location": "Nagpur, India",
        "skills": ["java", "kotlin", "flutter", "git", "rest api", "mysql"],
        "github": gh(8, 5, 1, 9, ["Dart", "Java", "Kotlin"], 760),
        "hackathons": [("Build for Bharat", "KisanMitra", "Finalist", "https://github.com/demo/kisanmitra")],
        "certs": [("Associate Android Developer", "Google")],
    },
    {
        "email": "demo.vikram@example.com",
        "name": "Vikram Rao",
        "headline": "Final-year student exploring web development",
        "location": "Hyderabad, India",
        "skills": ["html", "css", "javascript", "git"],
        "github": gh(3, 0, 0, 1, ["JavaScript", "HTML"], 210),
        "hackathons": [],
        "certs": [("Responsive Web Design", "freeCodeCamp")],
    },
    {
        "email": "demo.tanvi@example.com",
        "name": "Tanvi Desai",
        "headline": "Security-minded backend developer",
        "location": "Pune, India",
        "skills": ["python", "java", "spring boot", "postgresql", "docker", "git",
                   "linux", "rest api", "algorithms", "data structures",
                   "open source"],
        "github": gh(10, 18, 6, 22, ["Java", "Python"], 1400),
        "hackathons": [
            ("Smart India Hackathon", "PhishNet", "Winner", "https://github.com/demo/phishnet"),
            ("HackWithInfy", "AuthLens", "Participant", None),
        ],
        "certs": [("Oracle Certified Java Associate", "Oracle"),
                  ("Security+ Prep", "CompTIA")],
    },
]


async def reset() -> None:
    async with AsyncSessionLocal() as db:
        # Core delete: the database cascades to profiles, certificates, hackathons.
        result = await db.execute(delete(User).where(User.email.like(EMAIL_PATTERN)))
        await db.commit()
        print(f"Removed {result.rowcount} demo account(s).")


async def seed() -> None:
    password_hash = hash_password(DEMO_PASSWORD)
    now = datetime.now(timezone.utc)
    created = 0
    updated = 0

    async with AsyncSessionLocal() as db:
        for c in CANDIDATES:
            existing = await db.execute(select(User).where(User.email == c["email"]))
            existing_user = existing.scalar_one_or_none()

            if existing_user is not None:
                profile_result = await db.execute(
                    select(CandidateProfile).where(CandidateProfile.user_id == existing_user.id)
                )
                existing_profile = profile_result.scalar_one_or_none()
                if existing_profile is not None and (
                    list(existing_profile.skills or []) != c["skills"]
                    or existing_profile.headline != c["headline"]
                ):
                    existing_profile.skills = c["skills"]
                    existing_profile.headline = c["headline"]
                    updated += 1
                    print(f"update {c['email']} (skills and headline refreshed)")
                else:
                    print(f"skip   {c['email']} (up to date)")
                continue

            user = User(
                email=c["email"],
                hashed_password=password_hash,
                full_name=c["name"],
                role=UserRole.CANDIDATE,
            )
            db.add(user)
            await db.flush()

            profile = CandidateProfile(
                user_id=user.id,
                headline=c["headline"],
                location=c["location"],
                skills=c["skills"],
                resume_file_path="demo/seeded-resume.pdf",
                resume_text=f"Demo resume for {c['name']}.",
                github_username=c["github"]["username"],
                github_stats=c["github"],
                github_synced_at=now,
                certificates=[
                    Certificate(name=name, issuer=issuer, issue_date=date(2025, 6, 1))
                    for name, issuer in c["certs"]
                ],
                hackathons=[
                    Hackathon(
                        name=name,
                        project_name=project,
                        position=position,
                        project_url=url,
                        event_date=date(2025, 11, 15),
                    )
                    for name, project, position, url in c["hackathons"]
                ],
            )
            db.add(profile)
            created += 1
            print(f"create {c['email']}")

        await db.commit()

    print(f"\nDone. {created} created, {updated} updated. Demo password: {DEMO_PASSWORD}")


async def main() -> None:
    try:
        if "--reset" in sys.argv:
            await reset()
        else:
            await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())