"""Shared loading and scoring for the matching evaluation.

The dataset is synthetic (see dataset.json). Candidates and jobs are turned into
plain objects with the same attributes the real models have, then scored with the
real matching code, so the evaluation measures the code that actually ships.
"""

import json
from pathlib import Path
from types import SimpleNamespace

from app.services.embeddings import embed_texts, job_text, profile_text
from app.services.matching import compute_match, keyword_only_score
from app.services.talent_score import compute_talent_score

HERE = Path(__file__).resolve().parent
DATASET = HERE / "dataset.json"
LABELS = HERE / "labels.csv"


def _candidate(c: dict) -> SimpleNamespace:
    hackathons = [
        SimpleNamespace(
            name=h["name"],
            project_name=h.get("project_name"),
            position=h.get("position"),
            description=h.get("description"),
            project_url=h.get("project_url"),
            event_date=None,
        )
        for h in c["hackathons"]
    ]
    certificates = [
        SimpleNamespace(name=x["name"], issuer=x.get("issuer"), credential_url=None, issue_date=None)
        for x in c["certificates"]
    ]
    return SimpleNamespace(
        id=c["id"],
        name=c["name"],
        headline=c["headline"],
        bio=c["bio"],
        skills=c["skills"],
        github_stats=c["github_stats"],
        github_synced_at=True,  # the synthetic GitHub data counts as synced
        resume_file_path="synthetic",
        linkedin_text=None,
        hackathons=hackathons,
        certificates=certificates,
    )


def _job(j: dict) -> SimpleNamespace:
    return SimpleNamespace(
        id=j["id"],
        title=j["title"],
        description=j["description"],
        required_skills=j["required_skills"],
        nice_to_have_skills=j["nice_to_have_skills"],
    )


def load_dataset():
    raw = json.loads(DATASET.read_text(encoding="utf-8"))
    return [_candidate(c) for c in raw["candidates"]], [_job(j) for j in raw["jobs"]]


async def score_all(candidates, jobs) -> list[dict]:
    """One row per (job, candidate) pair with every signal the methods need."""
    profile_vectors = await embed_texts([profile_text(c) for c in candidates])
    job_vectors = await embed_texts([job_text(j) for j in jobs])
    talents = {c.id: compute_talent_score(c) for c in candidates}

    rows = []
    for job, jv in zip(jobs, job_vectors, strict=True):
        for cand, cv in zip(candidates, profile_vectors, strict=True):
            m = compute_match(job, cand, jv, cv, talent=talents[cand.id])
            rows.append(
                {
                    "job_id": job.id,
                    "candidate_id": cand.id,
                    "hybrid": m["match_percent"],
                    "keyword": keyword_only_score(job, cand),
                    "semantic": m["components"]["semantic"]["score"],
                    "components": m["components"],
                    "has_required": bool(job.required_skills),
                    "matched_required": m["matched_required"],
                }
            )
    return rows