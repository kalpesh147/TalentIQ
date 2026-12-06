"""Skill normalization shared by job postings and matching.

Candidates' skills come from resume_parser.extract_skills (canonical names from
KNOWN_SKILLS). Recruiters type skills freely, so this module maps what they
type onto the same canonical names. Matching is then exact on canonical names.
"""

from app.services.resume_parser import KNOWN_SKILLS, extract_skills

# Informal spellings and abbreviations -> canonical skill name.
SKILL_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "next": "next.js",
    "vuejs": "vue",
    "vue.js": "vue",
    "angularjs": "angular",
    "node": "node.js",
    "nodejs": "node.js",
    "expressjs": "express",
    "express.js": "express",
    "spring": "spring boot",
    "springboot": "spring boot",
    "py": "python",
    "python3": "python",
    "cpp": "c++",
    "golang": "go",
    "postgres": "postgresql",
    "psql": "postgresql",
    "mongo": "mongodb",
    "k8s": "kubernetes",
    "amazon web services": "aws",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "ml": "machine learning",
    "dl": "deep learning",
    "ds": "data structures",
    "dsa": "data structures",
    "restful api": "rest api",
    "restful apis": "rest api",
    "rest": "rest api",
    "rest apis": "rest api",
    "tailwindcss": "tailwind",
    "tailwind css": "tailwind",
    "genai": "generative ai",
    "huggingface": "hugging face",
    "opensource": "open source",
    "cicd": "ci/cd",
    "ci cd": "ci/cd",
    "ci-cd": "ci/cd",
    "microservice": "microservices",
    "powerbi": "power bi",
    "spark": "apache spark",
    "pyspark": "apache spark",
    "android development": "android",
    "mysql server": "mysql",
}

_KNOWN = set(KNOWN_SKILLS)


def normalize_skill(raw: str) -> str | None:
    """Map one typed skill to a canonical name, or None if it is not recognised."""
    cleaned = " ".join(raw.strip().lower().split())
    if not cleaned:
        return None
    if cleaned in _KNOWN:
        return cleaned
    if cleaned in SKILL_ALIASES:
        return SKILL_ALIASES[cleaned]
    # Fall back to the resume parser, which handles spelling variants
    # ("Gen AI", "LLMs", ...). Accept only when it finds exactly one skill.
    found = extract_skills(cleaned)
    if len(found) == 1:
        return found[0]
    return None


def normalize_skills(raw_skills: list[str]) -> tuple[list[str], list[str]]:
    """Return (canonical skills without duplicates, inputs that were not recognised)."""
    canonical: list[str] = []
    unknown: list[str] = []
    for raw in raw_skills:
        skill = normalize_skill(raw)
        if skill is None:
            if raw.strip():
                unknown.append(raw.strip())
        elif skill not in canonical:
            canonical.append(skill)
    return canonical, unknown