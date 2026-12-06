"""Semantic embeddings for candidate profiles and job postings.

Uses fastembed (ONNX, CPU, no PyTorch) with BAAI/bge-small-en-v1.5 (384 dims).
Vectors are stored in pgvector. A hash of the source text is stored next to
each vector so we only re-embed when the content actually changed.
"""

import asyncio
import hashlib
from pathlib import Path

from fastembed import TextEmbedding
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.embedding import ProfileEmbedding
from app.models.job import JobPosting
from app.models.profile import CandidateProfile

MODEL_NAME = "BAAI/bge-small-en-v1.5"
# backend/models_cache (already in .gitignore); resolved from this file so it
# works no matter which folder the server is started from.
CACHE_DIR = str(Path(__file__).resolve().parents[2] / "models_cache")

_model: TextEmbedding | None = None


def _get_model() -> TextEmbedding:
    global _model
    if _model is None:
        _model = TextEmbedding(MODEL_NAME, cache_dir=CACHE_DIR)
    return _model


def _embed_sync(texts: list[str]) -> list[list[float]]:
    return [vec.tolist() for vec in _get_model().embed(texts)]


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed in a worker thread so the event loop is never blocked."""
    return await asyncio.to_thread(_embed_sync, texts)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def profile_text(profile: CandidateProfile) -> str:
    """Only fields a recruiter can already see on the candidate's detail page."""
    gh = profile.github_stats or {}
    parts = []
    if profile.headline:
        parts.append(profile.headline)
    if profile.bio:
        parts.append(profile.bio)
    if profile.skills:
        parts.append("Skills: " + ", ".join(profile.skills))
    languages = gh.get("top_languages") or []
    if languages:
        parts.append("GitHub languages: " + ", ".join(str(x) for x in languages))
    for h in profile.hackathons or []:
        pieces = [h.name, h.project_name or "", h.description or ""]
        parts.append("Hackathon: " + " ".join(p for p in pieces if p))
    for c in profile.certificates or []:
        parts.append("Certificate: " + " ".join(p for p in (c.name, c.issuer or "") if p))
    return "\n".join(parts)


def job_text(job: JobPosting) -> str:
    parts = [job.title, job.description]
    if job.required_skills:
        parts.append("Required skills: " + ", ".join(job.required_skills))
    if job.nice_to_have_skills:
        parts.append("Nice to have: " + ", ".join(job.nice_to_have_skills))
    return "\n".join(p for p in parts if p)


async def ensure_profile_embeddings(
    db: AsyncSession, profiles: list[CandidateProfile]
) -> dict:
    """Return {profile_id: vector}, re-embedding only profiles whose text changed."""
    if not profiles:
        return {}

    ids = [p.id for p in profiles]
    result = await db.execute(
        select(ProfileEmbedding).where(ProfileEmbedding.profile_id.in_(ids))
    )
    existing = {row.profile_id: row for row in result.scalars().all()}

    vectors: dict = {}
    stale: list[tuple[CandidateProfile, str]] = []
    for profile in profiles:
        text = profile_text(profile)
        digest = _hash(text)
        row = existing.get(profile.id)
        if row is not None and row.content_hash == digest:
            vectors[profile.id] = list(row.embedding)
        else:
            stale.append((profile, text))

    if stale:
        new_vectors = await embed_texts([text for _, text in stale])
        for (profile, text), vector in zip(stale, new_vectors):
            digest = _hash(text)
            row = existing.get(profile.id)
            if row is None:
                db.add(
                    ProfileEmbedding(
                        profile_id=profile.id, embedding=vector, content_hash=digest
                    )
                )
            else:
                row.embedding = vector
                row.content_hash = digest
            vectors[profile.id] = vector
        await db.commit()

    return vectors


async def ensure_job_embedding(db: AsyncSession, job: JobPosting) -> list[float]:
    """Return the job's vector, re-embedding only if its text changed."""
    text = job_text(job)
    digest = _hash(text)
    if job.embedding is not None and job.embedding_hash == digest:
        return list(job.embedding)

    vector = (await embed_texts([text]))[0]
    job.embedding = vector
    job.embedding_hash = digest
    await db.commit()
    return vector