from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes import (
    assessments,
    auth,
    github,
    profile,
    recruiter,
    recruiter_jobs,
    recruiter_analytics,
    candidate_jobs,
    integrity,
    resume,
    score,
)
from app.core.config import settings
from app.core.database import engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: nothing to do yet. Shutdown: release database connections.
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    description="AI Talent Intelligence & Recruitment Platform API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(resume.router)
app.include_router(github.router)
app.include_router(score.router)
app.include_router(recruiter.router)
app.include_router(recruiter_jobs.router)
app.include_router(recruiter_analytics.router)
app.include_router(integrity.recruiter_router)
app.include_router(integrity.candidate_router)
app.include_router(candidate_jobs.router)
app.include_router(assessments.router)


@app.get("/", tags=["meta"])
async def root() -> dict:
    return {"name": settings.app_name, "status": "running", "docs": "/docs"}


@app.get("/health", tags=["meta"])
async def health(db: AsyncSession = Depends(get_db)) -> dict:
    """Checks that the API can reach Postgres and that pgvector is installed."""
    await db.execute(text("SELECT 1"))
    result = await db.execute(
        text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
    )
    version = result.scalar_one_or_none()
    return {
        "status": "ok",
        "database": "connected",
        "pgvector": version or "not installed",
    }