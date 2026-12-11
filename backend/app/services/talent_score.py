"""Rule-based Talent Score.

Deterministic and explainable: every dimension returns a score (0-100), the
evidence that produced it, and how much to trust it. No LLM is involved here.
"""

WEIGHTS = {
    "coding_ability": 0.22,
    "project_quality": 0.18,
    "leadership": 0.10,
    "problem_solving": 0.15,
    "innovation": 0.13,
    "community": 0.10,
    "technical_consistency": 0.12,
}

PLACEMENT_WORDS = (
    "winner", "champion", "1st", "2nd", "3rd", "first", "second", "third",
    "runner", "finalist", "top",
)

EMERGING_SKILLS = {
    "nlp", "machine learning", "deep learning", "tensorflow", "pytorch",
    "scikit-learn", "opencv", "iot", "solidity", "raspberry pi", "arduino",
}

LABEL_BANDS = [
    (80, "Exceptional"),
    (65, "Strong"),
    (45, "Solid"),
    (25, "Developing"),
    (0, "Getting started"),
]


def _scale(value: float, full_marks_at: float) -> float:
    """Linear 0-100, reaching 100 once `value` hits `full_marks_at`."""
    if full_marks_at <= 0:
        return 0.0
    return max(0.0, min(100.0, value / full_marks_at * 100))


def _dimension(parts: list[tuple[float, float]], evidence: list[str], confidence: str) -> dict:
    """`parts` is a list of (weight, score_0_to_100); weights should sum to 1."""
    total = sum(weight * score for weight, score in parts)
    return {"score": round(total), "evidence": evidence, "confidence": confidence}


VERIFIED_SKILLS_BONUS = 15  # max points added to coding ability
CODING_TEST_BONUS = 25  # max points added to problem solving


def _add_bonus(dim: dict, points: float, evidence: str, confidence: str | None = None) -> None:
    """Verified evidence can only raise a dimension, never lower it."""
    dim["score"] = min(100, round(dim["score"] + points))
    dim["evidence"].append(evidence)
    if confidence:
        dim["confidence"] = confidence


def _label_for(score: int) -> str:
    for threshold, label in LABEL_BANDS:
        if score >= threshold:
            return label
    return LABEL_BANDS[-1][1]


def compute_talent_score(profile) -> dict:
    """`profile` is a CandidateProfile (or anything with the same attributes)."""
    gh = profile.github_stats or {}
    skills = {s.lower() for s in (profile.skills or [])}
    hackathons = list(profile.hackathons or [])
    certificates = list(profile.certificates or [])

    original_repos = gh.get("original_repo_count", 0)
    stars = gh.get("total_stars", 0)
    forks = gh.get("total_forks_received", 0)
    followers = gh.get("followers", 0)
    languages = gh.get("top_languages", [])
    account_age_days = gh.get("account_age_days", 0)

    placements = sum(
        1
        for h in hackathons
        if h.position and any(word in h.position.lower() for word in PLACEMENT_WORDS)
    )
    hackathons_with_project = sum(1 for h in hackathons if h.project_url)
    emerging = len(skills & EMERGING_SKILLS)
    has_dsa = bool(skills & {"data structures", "algorithms"})

    dimensions = {
        "coding_ability": _dimension(
            [
                (0.40, _scale(len(skills), 15)),
                (0.35, _scale(original_repos, 15)),
                (0.25, _scale(len(languages), 4)),
            ],
            [
                f"{len(skills)} skills detected from resume",
                f"{original_repos} original GitHub repositories",
                f"{len(languages)} primary programming languages",
            ],
            "medium",
        ),
        "project_quality": _dimension(
            [
                (0.30, _scale(stars + forks, 50)),
                (0.30, _scale(original_repos, 10)),
                (0.40, _scale(hackathons_with_project, 3)),
            ],
            [
                f"{stars} stars and {forks} forks received",
                f"{original_repos} original repositories",
                f"{hackathons_with_project} hackathon projects with a link",
            ],
            "medium",
        ),
        "leadership": _dimension(
            [
                (0.60, _scale(placements, 3)),
                (0.20, _scale(len(hackathons), 4)),
                (0.20, _scale(followers, 50)),
            ],
            [
                f"{placements} hackathon placements",
                f"{len(hackathons)} hackathons entered",
                f"{followers} GitHub followers",
            ],
            "low",
        ),
        "problem_solving": _dimension(
            [
                (0.50, _scale(placements, 3)),
                (0.30, 100.0 if has_dsa else 0.0),
                (0.20, _scale(len(hackathons), 4)),
            ],
            [
                f"{placements} hackathon placements",
                "Data structures / algorithms listed" if has_dsa else "No DSA skills detected",
                f"{len(hackathons)} hackathons entered",
            ],
            "low",
        ),
        "innovation": _dimension(
            [
                (0.40, _scale(len(hackathons), 4)),
                (0.30, _scale(emerging, 4)),
                (0.30, _scale(original_repos, 10)),
            ],
            [
                f"{len(hackathons)} hackathons entered",
                f"{emerging} emerging-tech skills (AI/ML, IoT, etc.)",
                f"{original_repos} original repositories",
            ],
            "medium",
        ),
        "community": _dimension(
            [
                (0.30, _scale(followers, 30)),
                (0.40, _scale(len(hackathons), 4)),
                (0.30, _scale(len(certificates), 4)),
            ],
            [
                f"{followers} GitHub followers",
                f"{len(hackathons)} hackathons entered",
                f"{len(certificates)} certificates",
            ],
            "medium",
        ),
        "technical_consistency": _dimension(
            [
                (0.50, _scale(account_age_days, 1095)),
                (0.50, _scale(original_repos, 10)),
            ],
            [
                f"GitHub account is {account_age_days} days old",
                f"{original_repos} original repositories",
            ],
            "low",
        ),
    }

    verification = getattr(profile, "verification", None) or {}
    verified = verification.get("verified_skills") or []
    if verified:
        _add_bonus(
            dimensions["coding_ability"],
            VERIFIED_SKILLS_BONUS * _scale(len(verified), 3) / 100,
            f"{len(verified)} skill(s) verified by quiz: "
            + ", ".join(v["skill"] for v in verified[:5]),
            "high" if len(verified) >= 3 else "medium",
        )
    coding_best = verification.get("coding_best")
    if coding_best is not None:
        _add_bonus(
            dimensions["problem_solving"],
            CODING_TEST_BONUS * coding_best / 100,
            f"Best coding test result: {coding_best}%",
            "medium",
        )

    overall = round(sum(WEIGHTS[name] * dim["score"] for name, dim in dimensions.items()))

    data_sources = {
        "resume": bool(profile.resume_file_path),
        "github": bool(profile.github_synced_at),
        "certificates": bool(certificates),
        "hackathons": bool(hackathons),
        "linkedin": bool(profile.linkedin_text),
    }

    return {
        "overall": overall,
        "label": _label_for(overall),
        "dimensions": dimensions,
        "weights": WEIGHTS,
        "data_sources": data_sources,
        "data_completeness": round(sum(data_sources.values()) / len(data_sources) * 100),
    }