"""Hybrid candidate-job matching.

match % = weighted blend of
  - required-skill coverage   (explainable, exact on canonical skill names)
  - semantic similarity       (embedding cosine, catches related experience)
  - nice-to-have coverage
  - Talent Score              (weight 0: reported next to the match, not part of it)

Everything here is deterministic. No LLM is involved, so every number can be
explained and reproduced.
"""

from app.services.talent_score import compute_talent_score

WEIGHTS = {
    "required_skills": 0.45,
    "semantic": 0.30,
    "nice_to_have": 0.10,
    # Weight 0 since the matching evaluation (eval/RESULTS.md): leaving Talent
    # Score out of the fit score ranked as well or better on 2 of 10 jobs and
    # worse on none. Job fit should not rise with GitHub stars; the Talent Score
    # is still computed and shown beside the match.
    "talent_score": 0.0,
}

# Cosine similarity of bge-small-en-v1.5 rarely goes below ~0.45 even for
# unrelated text, so raw cosine is rescaled: FLOOR -> 0, CEIL -> 100.
# Starting calibration; to be tuned on the labeled evaluation set.
SEMANTIC_FLOOR = 0.45
SEMANTIC_CEIL = 0.85

# Share of the score removed when ALL required skills are missing; scales
# linearly with how many are missing. 0.5 means a candidate with 1 of 3
# required skills keeps 1 - 0.5 * (2/3) = 67% of the blended score. It does not
# change who ranks first (eval/RESULTS.md); it makes the percentage honest:
# non-fits scored 50%+ fell from 5% to 2% and the average for non-fits from
# 28 to 17. 0.7 separated slightly more but also pushed partial fits too low.
COVERAGE_PENALTY = 0.5

# If a job lists required skills and the candidate has none of them,
# semantic similarity alone must not carry the match above this.
NO_REQUIRED_MATCH_CAP = 45


# A broad skill is credited when the candidate lists a narrower one that
# clearly requires it. Kept small and conservative: every entry must be
# defensible to a recruiter. Credited skills are reported as "implied".
IMPLIED_BY = {
    "machine learning": {
        "deep learning", "tensorflow", "pytorch", "scikit-learn", "keras",
    },
    "deep learning": {"tensorflow", "pytorch", "keras"},
}


def expand_implied(have: set[str]) -> set[str]:
    out = set(have)
    for broad, narrow in IMPLIED_BY.items():
        if have & narrow:
            out.add(broad)
    return out


def cosine(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def semantic_score(cos: float) -> float:
    """Rescale raw cosine to 0-100."""
    scaled = (cos - SEMANTIC_FLOOR) / (SEMANTIC_CEIL - SEMANTIC_FLOOR) * 100
    return max(0.0, min(100.0, scaled))


def _coverage(wanted: list[str], have: set[str]) -> tuple[list[str], list[str]]:
    matched = [s for s in wanted if s in have]
    missing = [s for s in wanted if s not in have]
    return matched, missing


def keyword_only_score(job, profile) -> int:
    """Baseline used in the evaluation: skill overlap only, no embeddings."""
    have = {s.lower() for s in (profile.skills or [])}
    required = [s.lower() for s in (job.required_skills or [])]
    nice = [s.lower() for s in (job.nice_to_have_skills or [])]
    parts = []
    if required:
        parts.append((0.8, len(_coverage(required, have)[0]) / len(required) * 100))
    if nice:
        parts.append((0.2, len(_coverage(nice, have)[0]) / len(nice) * 100))
    if not parts:
        return 0
    total_weight = sum(w for w, _ in parts)
    return round(sum(w * s for w, s in parts) / total_weight)


def compute_match(job, profile, job_vector, profile_vector, talent: dict | None = None) -> dict:
    """Score one candidate against one job. Returns the percent and the evidence."""
    explicit = {s.lower() for s in (profile.skills or [])}
    have = expand_implied(explicit)
    required = [s.lower() for s in (job.required_skills or [])]
    nice = [s.lower() for s in (job.nice_to_have_skills or [])]

    matched_required, missing_required = _coverage(required, have)
    matched_nice, missing_nice = _coverage(nice, have)
    implied_required = [s for s in matched_required if s not in explicit]
    talent = talent or compute_talent_score(profile)

    components: dict[str, dict] = {}
    if required:
        components["required_skills"] = {
            "score": round(len(matched_required) / len(required) * 100),
            "weight": WEIGHTS["required_skills"],
        }
    if nice:
        components["nice_to_have"] = {
            "score": round(len(matched_nice) / len(nice) * 100),
            "weight": WEIGHTS["nice_to_have"],
        }

    raw_cosine = None
    if job_vector is not None and profile_vector is not None:
        raw_cosine = cosine(job_vector, profile_vector)
        components["semantic"] = {
            "score": round(semantic_score(raw_cosine)),
            "weight": WEIGHTS["semantic"],
        }

    components["talent_score"] = {
        "score": talent["overall"],
        "weight": WEIGHTS["talent_score"],
    }

    total_weight = sum(c["weight"] for c in components.values())
    percent = sum(c["weight"] * c["score"] for c in components.values()) / total_weight

    if required:
        coverage = len(matched_required) / len(required)
        percent *= 1 - COVERAGE_PENALTY * (1 - coverage)

    capped = False
    if required and not matched_required and percent > NO_REQUIRED_MATCH_CAP:
        percent = NO_REQUIRED_MATCH_CAP
        capped = True

    # Effective weights after dropping parts the job does not use.
    for c in components.values():
        c["effective_weight"] = round(c["weight"] / total_weight, 3)

    return {
        "match_percent": round(percent),
        "components": components,
        "matched_required": matched_required,
        "missing_required": missing_required,
        "implied_required": implied_required,
        "matched_nice": matched_nice,
        "missing_nice": missing_nice,
        "semantic_cosine": round(raw_cosine, 3) if raw_cosine is not None else None,
        "capped_no_required_match": capped,
        "talent_label": talent["label"],
    }


def rank_candidates(job, profiles, job_vector, profile_vectors: dict) -> list[dict]:
    """Score every profile against the job, best first."""
    rows = []
    for profile in profiles:
        result = compute_match(
            job, profile, job_vector, profile_vectors.get(profile.id)
        )
        result["profile"] = profile
        rows.append(result)
    rows.sort(key=lambda r: (-r["match_percent"], r["profile"].user.full_name.lower()))
    return rows