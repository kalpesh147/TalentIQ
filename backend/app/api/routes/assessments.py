"""Skill quizzes and coding tests for candidates.

Answer keys, test seeds and hidden tests stay on the server. A finished attempt
refreshes `CandidateProfile.verification`, which the Talent Score and the
recruiter views read.
"""

import asyncio
import random
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_roles
from app.api.routes.profile import _get_or_create_profile
from app.core.database import get_db
from app.models.assessment import SkillAssessment
from app.models.profile import CandidateProfile
from app.models.user import UserRole
from app.services import coding_problems as cp
from app.services import quiz as quiz_service
from app.services.code_runner import run_python

router = APIRouter(
    prefix="/api/assessments",
    tags=["assessments"],
    dependencies=[Depends(require_roles(UserRole.CANDIDATE))],
)

QUIZ_ATTEMPTS_PER_DAY = 3  # per skill
CODING_ATTEMPTS_PER_DAY = 3
QUIZ_TIME_MINUTES = 60
CODING_TIME_MINUTES = 90

_RUN_WINDOW_SECONDS = 60
_RUN_MAX_CALLS = 20
_run_calls: dict[uuid.UUID, deque[float]] = defaultdict(deque)


def _check_run_limit(user_id: uuid.UUID) -> None:
    now = time.monotonic()
    calls = _run_calls[user_id]
    while calls and now - calls[0] > _RUN_WINDOW_SECONDS:
        calls.popleft()
    if len(calls) >= _RUN_MAX_CALLS:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many test runs. Wait a moment.")
    calls.append(now)


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _profile(db: AsyncSession, user_id: uuid.UUID) -> CandidateProfile:
    return await _get_or_create_profile(db, user_id)


async def _own_attempt(
    db: AsyncSession, attempt_id: uuid.UUID, user_id: uuid.UUID, kind: str
) -> SkillAssessment:
    attempt = await db.get(SkillAssessment, attempt_id)
    if attempt is None or attempt.user_id != user_id or attempt.kind != kind:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attempt not found")
    return attempt


def _expired(attempt: SkillAssessment, minutes: int) -> bool:
    return _now() - attempt.created_at > timedelta(minutes=minutes)


async def _count_recent(
    db: AsyncSession, user_id: uuid.UUID, kind: str, subject: str | None = None
) -> int:
    query = select(func.count()).select_from(SkillAssessment).where(
        SkillAssessment.user_id == user_id,
        SkillAssessment.kind == kind,
        SkillAssessment.created_at > _now() - timedelta(hours=24),
    )
    if subject is not None:
        query = query.where(SkillAssessment.subject == subject)
    return (await db.execute(query)).scalar_one()


async def refresh_verification(db: AsyncSession, profile: CandidateProfile) -> dict:
    """Recompute the summary stored on the profile from finished attempts."""
    rows = (
        await db.execute(
            select(SkillAssessment).where(
                SkillAssessment.user_id == profile.user_id,
                SkillAssessment.status == "completed",
            )
        )
    ).scalars().all()

    best_quiz: dict[str, int] = {}
    coding_scores: list[int] = []
    quiz_attempts = coding_attempts = 0
    for row in rows:
        if row.score is None:
            continue
        if row.kind == "quiz":
            quiz_attempts += 1
            best_quiz[row.subject] = max(best_quiz.get(row.subject, 0), row.score)
        else:
            coding_attempts += 1
            coding_scores.append(row.score)

    verified = [
        {"skill": skill, "score": score}
        for skill, score in sorted(best_quiz.items(), key=lambda kv: -kv[1])
        if score >= quiz_service.VERIFIED_AT
    ]
    summary = {
        "verified_skills": verified,
        "quiz_scores": best_quiz,
        "coding_best": max(coding_scores) if coding_scores else None,
        "quiz_attempts": quiz_attempts,
        "coding_attempts": coding_attempts,
    }
    profile.verification = summary
    return summary


# ---------------------------------------------------------------- overview


@router.get("/overview")
async def overview(current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> dict:
    profile = await _profile(db, current_user.id)
    summary = await refresh_verification(db, profile)
    await db.commit()

    best = summary["quiz_scores"]
    skills = [
        {"skill": s, "best_score": best.get(s.lower()), "verified": best.get(s.lower(), -1) >= quiz_service.VERIFIED_AT}
        for s in (profile.skills or [])
    ]
    open_attempts = (
        await db.execute(
            select(SkillAssessment).where(
                SkillAssessment.user_id == current_user.id,
                SkillAssessment.status == "in_progress",
            )
        )
    ).scalars().all()
    return {
        "skills": skills,
        "verified_at": quiz_service.VERIFIED_AT,
        "coding_best": summary["coding_best"],
        "coding_attempts": summary["coding_attempts"],
        "open": [
            {"id": str(a.id), "kind": a.kind, "subject": a.subject}
            for a in open_attempts
            if not _expired(a, CODING_TIME_MINUTES)
        ],
        "limits": {
            "quiz_per_skill_per_day": QUIZ_ATTEMPTS_PER_DAY,
            "coding_per_day": CODING_ATTEMPTS_PER_DAY,
        },
    }


# -------------------------------------------------------------------- quiz


class QuizStart(BaseModel):
    skill: str = Field(min_length=1, max_length=60)


class QuizSubmit(BaseModel):
    answers: list[int | None] = Field(max_length=20)


def _quiz_view(attempt: SkillAssessment) -> dict:
    return {
        "id": str(attempt.id),
        "skill": attempt.subject,
        "minutes": QUIZ_TIME_MINUTES,
        "questions": quiz_service.public_questions(attempt.payload["questions"]),
    }


@router.post("/quiz")
async def start_quiz(
    body: QuizStart, current_user: CurrentUser, db: AsyncSession = Depends(get_db)
) -> dict:
    profile = await _profile(db, current_user.id)
    skill = quiz_service.clean_skill(body.skill).lower()
    if skill not in {s.lower() for s in (profile.skills or [])}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can only verify skills on your profile.")

    # Resume an unfinished quiz instead of generating a fresh one.
    open_attempt = (
        await db.execute(
            select(SkillAssessment).where(
                SkillAssessment.user_id == current_user.id,
                SkillAssessment.kind == "quiz",
                SkillAssessment.subject == skill,
                SkillAssessment.status == "in_progress",
            )
        )
    ).scalars().first()
    if open_attempt and not _expired(open_attempt, QUIZ_TIME_MINUTES):
        return _quiz_view(open_attempt)
    if open_attempt:
        open_attempt.status = "expired"

    if await _count_recent(db, current_user.id, "quiz", skill) >= QUIZ_ATTEMPTS_PER_DAY:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"You can take this quiz {QUIZ_ATTEMPTS_PER_DAY} times a day. Try again tomorrow.",
        )

    try:
        questions = await quiz_service.generate_quiz(skill)
    except quiz_service.QuizUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from None

    attempt = SkillAssessment(
        user_id=current_user.id,
        kind="quiz",
        subject=skill,
        payload={"questions": questions},
        result={},
    )
    db.add(attempt)
    await db.commit()
    await db.refresh(attempt)
    return _quiz_view(attempt)


@router.post("/quiz/{attempt_id}/submit")
async def submit_quiz(
    attempt_id: uuid.UUID,
    body: QuizSubmit,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    attempt = await _own_attempt(db, attempt_id, current_user.id, "quiz")
    if attempt.status != "in_progress":
        raise HTTPException(status.HTTP_409_CONFLICT, "This quiz is already finished.")
    if _expired(attempt, QUIZ_TIME_MINUTES + 5):
        attempt.status = "expired"
        await db.commit()
        raise HTTPException(status.HTTP_410_GONE, "Time ran out. Start the quiz again.")

    questions = attempt.payload["questions"]
    answers = [
        a if isinstance(a, int) and 0 <= a < quiz_service.OPTIONS_PER_QUESTION else None
        for a in body.answers
    ]
    try:
        result = quiz_service.grade_quiz(questions, answers)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from None

    attempt.status = "completed"
    attempt.score = result["score"]
    attempt.result = result
    attempt.completed_at = _now()
    profile = await _profile(db, current_user.id)
    await refresh_verification(db, profile)
    await db.commit()
    return {**result, "skill": attempt.subject}


# ------------------------------------------------------------------ coding


class CodingRun(BaseModel):
    problem_id: str
    code: str = Field(max_length=10000)


class CodingSubmit(BaseModel):
    solutions: dict[str, str] = Field(max_length=5)


def _coding_view(attempt: SkillAssessment) -> dict:
    return {
        "id": str(attempt.id),
        "minutes": CODING_TIME_MINUTES,
        "problems": [
            cp.public_view(cp.get_problem(pid)) for pid in attempt.payload["problem_ids"]
        ],
    }


def _attempt_tests(attempt: SkillAssessment, problem_id: str) -> tuple[dict, list[dict]]:
    if problem_id not in attempt.payload["problem_ids"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "That problem is not part of this attempt.")
    problem = cp.get_problem(problem_id)
    return problem, cp.build_tests(problem, attempt.payload["seed"])


@router.post("/coding")
async def start_coding(
    current_user: CurrentUser, db: AsyncSession = Depends(get_db)
) -> dict:
    await _profile(db, current_user.id)
    open_attempt = (
        await db.execute(
            select(SkillAssessment).where(
                SkillAssessment.user_id == current_user.id,
                SkillAssessment.kind == "coding",
                SkillAssessment.status == "in_progress",
            )
        )
    ).scalars().first()
    if open_attempt and not _expired(open_attempt, CODING_TIME_MINUTES):
        return _coding_view(open_attempt)
    if open_attempt:
        open_attempt.status = "expired"

    if await _count_recent(db, current_user.id, "coding") >= CODING_ATTEMPTS_PER_DAY:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"You can take the coding test {CODING_ATTEMPTS_PER_DAY} times a day.",
        )

    # Avoid repeating problems this candidate has already seen, when possible.
    seen_rows = (
        await db.execute(
            select(SkillAssessment.payload).where(
                SkillAssessment.user_id == current_user.id, SkillAssessment.kind == "coding"
            )
        )
    ).scalars().all()
    seen = {pid for payload in seen_rows for pid in payload.get("problem_ids", [])}
    seed = random.SystemRandom().randrange(1, 2**31)
    problems = cp.pick_problems(seed, exclude=seen)

    attempt = SkillAssessment(
        user_id=current_user.id,
        kind="coding",
        subject="coding",
        payload={"seed": seed, "problem_ids": [p["id"] for p in problems]},
        result={},
    )
    db.add(attempt)
    await db.commit()
    await db.refresh(attempt)
    return _coding_view(attempt)


@router.get("/coding/{attempt_id}")
async def get_coding(
    attempt_id: uuid.UUID, current_user: CurrentUser, db: AsyncSession = Depends(get_db)
) -> dict:
    attempt = await _own_attempt(db, attempt_id, current_user.id, "coding")
    if attempt.status == "completed":
        return {"id": str(attempt.id), "status": "completed", "result": attempt.result}
    if attempt.status != "in_progress" or _expired(attempt, CODING_TIME_MINUTES):
        raise HTTPException(status.HTTP_410_GONE, "This attempt has expired.")
    return {**_coding_view(attempt), "status": "in_progress"}


def _visible_rows(tests: list[dict], rows: list[dict]) -> list[dict]:
    out = []
    for test, row in zip(tests[: cp.VISIBLE_TESTS], rows[: cp.VISIBLE_TESTS], strict=False):
        out.append(
            {
                "args": test["args"],
                "expected": test["expected"],
                "ok": row["ok"],
                "got": row["got"],
                "error": row["error"],
            }
        )
    return out


@router.post("/coding/{attempt_id}/run")
async def run_coding(
    attempt_id: uuid.UUID,
    body: CodingRun,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Practice run: visible tests only, nothing is scored."""
    attempt = await _own_attempt(db, attempt_id, current_user.id, "coding")
    if attempt.status != "in_progress" or _expired(attempt, CODING_TIME_MINUTES):
        raise HTTPException(status.HTTP_410_GONE, "This attempt is over.")
    _check_run_limit(current_user.id)
    problem, tests = _attempt_tests(attempt, body.problem_id)
    visible = tests[: cp.VISIBLE_TESTS]
    out = await run_python(body.code, problem["function"], visible)
    return {
        "tests": _visible_rows(visible, out["tests"]),
        "timed_out": out["timed_out"],
        "error": out["fatal"],
    }


@router.post("/coding/{attempt_id}/submit")
async def submit_coding(
    attempt_id: uuid.UUID,
    body: CodingSubmit,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    attempt = await _own_attempt(db, attempt_id, current_user.id, "coding")
    if attempt.status != "in_progress":
        raise HTTPException(status.HTTP_409_CONFLICT, "This attempt is already finished.")
    if _expired(attempt, CODING_TIME_MINUTES + 5):
        attempt.status = "expired"
        await db.commit()
        raise HTTPException(status.HTTP_410_GONE, "Time ran out. Start a new attempt.")
    _check_run_limit(current_user.id)

    problem_ids = attempt.payload["problem_ids"]
    built = [_attempt_tests(attempt, pid) for pid in problem_ids]
    runs = await asyncio.gather(
        *[
            run_python(body.solutions.get(problem["id"], ""), problem["function"], tests)
            for problem, tests in built
        ]
    )

    per_problem = []
    for (problem, tests), out in zip(built, runs, strict=True):
        passed = sum(1 for t in out["tests"] if t["ok"])
        hidden_rows = out["tests"][cp.VISIBLE_TESTS:]
        per_problem.append(
            {
                "id": problem["id"],
                "title": problem["title"],
                "passed": passed,
                "total": len(tests),
                "score": round(passed / len(tests) * 100),
                "visible": _visible_rows(tests, out["tests"]),
                "hidden_passed": sum(1 for t in hidden_rows if t["ok"]),
                "hidden_total": len(hidden_rows),
                "timed_out": out["timed_out"],
                "error": out["fatal"],
            }
        )

    score = round(sum(p["score"] for p in per_problem) / len(per_problem))
    result = {"score": score, "problems": per_problem}
    attempt.status = "completed"
    attempt.score = score
    attempt.result = result
    attempt.completed_at = _now()
    profile = await _profile(db, current_user.id)
    await refresh_verification(db, profile)
    await db.commit()
    return result