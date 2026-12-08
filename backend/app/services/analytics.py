"""Hiring analytics: pure aggregation functions.

Nothing here touches the database or an LLM. The route loads rows and passes
plain objects in, so every number can be reproduced and tested on its own.
"""

from collections import Counter
from datetime import date, timedelta

from app.services.matching import expand_implied

STAGE_ORDER = ("applied", "shortlisted", "interview", "offer", "rejected")
BAND_ORDER = ("Getting started", "Developing", "Solid", "Strong", "Exceptional")

# A skill is flagged scarce when fewer than this share of candidates have it
# but open jobs ask for it. A readable heuristic, not a statistical claim.
SCARCE_BELOW = 0.20


def funnel(stage_counts: dict[str, int]) -> dict:
    """Stages are the current stage of each application, so "reached" counts
    people who are at that stage or further along. Rejected applications are
    shown separately; where in the process they were rejected is not recorded."""
    c = {s: stage_counts.get(s, 0) for s in STAGE_ORDER}
    total = sum(c.values())
    reached = {
        "applied": total,
        "shortlisted": c["shortlisted"] + c["interview"] + c["offer"],
        "interview": c["interview"] + c["offer"],
        "offer": c["offer"],
    }
    steps = []
    previous = None
    for stage in ("applied", "shortlisted", "interview", "offer"):
        n = reached[stage]
        steps.append(
            {
                "stage": stage,
                "count": n,
                "pct_of_applied": round(n / total * 100) if total else 0,
                "pct_of_previous": (round(n / previous * 100) if previous else None),
            }
        )
        previous = n
    return {"total": total, "rejected": c["rejected"], "steps": steps}


def skill_demand_supply(jobs, profiles, top: int = 15) -> dict:
    """Demand = open jobs that require the skill. Supply = candidates who list it,
    or whose listed skills imply it (the same rule job matching uses, so the two
    never disagree about who has a skill)."""
    demand = Counter()
    for job in jobs:
        if job.status != "open":
            continue
        for skill in {s.lower() for s in (job.required_skills or [])}:
            demand[skill] += 1

    total = len(profiles)
    supply = Counter()
    for p in profiles:
        for skill in expand_implied({s.lower() for s in (p.skills or [])}):
            supply[skill] += 1

    rows = []
    for skill, d in demand.items():
        have = supply.get(skill, 0)
        share = have / total if total else 0.0
        rows.append(
            {
                "skill": skill,
                "demand_jobs": d,
                "supply_candidates": have,
                "supply_pct": round(share * 100),
                "scarce": share < SCARCE_BELOW,
            }
        )
    rows.sort(key=lambda r: (-r["demand_jobs"], r["supply_candidates"], r["skill"]))
    return {"total_candidates": total, "scarce_below_pct": round(SCARCE_BELOW * 100), "items": rows[:top]}


def score_distribution(labels: list[str]) -> list[dict]:
    counts = Counter(labels)
    total = len(labels)
    return [
        {
            "band": band,
            "count": counts.get(band, 0),
            "pct": round(counts.get(band, 0) / total * 100) if total else 0,
        }
        for band in BAND_ORDER
    ]


def daily_counts(dates: list[date], days: int, today: date) -> list[dict]:
    """Applications per day for the last `days` days, zero-filled."""
    counts = Counter(dates)
    start = today - timedelta(days=days - 1)
    return [
        {"date": (start + timedelta(days=i)).isoformat(), "count": counts.get(start + timedelta(days=i), 0)}
        for i in range(days)
    ]