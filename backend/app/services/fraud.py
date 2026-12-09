"""Profile integrity checks ("fraud detection").

Rule-based and explainable. Nothing here decides that someone is lying: each
check looks for an inconsistency, reports the evidence, and the result is a
*review priority* for a human. No LLM is involved, so every flag can be
reproduced and explained.

Two kinds of checks:
  - within one profile: skills vs GitHub, certificates, hackathons, dates
  - across profiles:    shared GitHub account, shared portfolio, copied resume
"""

import re
from datetime import date
from urllib.parse import urlparse

from app.services.talent_score import PLACEMENT_WORDS

SEVERITY_POINTS = {"high": 40, "medium": 20, "low": 8, "info": 0}

# Review priority from total points.
PRIORITY_BANDS = [(40, "High"), (20, "Medium"), (1, "Low"), (0, "None")]

# Thresholds, in one place so they are easy to read and to justify.
RESUME_OVERLAP_HIGH = 0.85
RESUME_OVERLAP_MEDIUM = 0.60
MIN_RESUME_CHARS = 300
SHINGLE_WORDS = 5
SKILL_INFLATION_COUNT = 18
YOUNG_ACCOUNT_DAYS = 180
STARS_FOR_YOUNG_ACCOUNT = 100
KEYWORD_REPEAT = 12
BULK_CERTS_SAME_DAY = 4
BULK_CERTS_WITHIN_DAYS = (5, 7)

# Skills that are programming languages, and the GitHub language names that
# would show up if the candidate really wrote code in them.
LANGUAGE_SKILLS = {
    "python": {"Python", "Jupyter Notebook"},
    "javascript": {"JavaScript", "TypeScript"},
    "typescript": {"TypeScript"},
    "java": {"Java", "Kotlin"},
    "c++": {"C++", "C"},
    "c#": {"C#"},
    "go": {"Go"},
    "rust": {"Rust"},
    "php": {"PHP"},
    "kotlin": {"Kotlin", "Java"},
    "swift": {"Swift"},
}

# Known certificate issuers and the web domains their credentials live on.
ISSUER_DOMAINS = {
    "coursera": ("coursera.org",),
    "udemy": ("udemy.com",),
    "nptel": ("nptel.ac.in", "nptel.ac.in"),
    "amazon": ("aws.amazon.com", "credly.com", "certmetrics.com", "amazon.com"),
    "aws": ("aws.amazon.com", "credly.com", "certmetrics.com", "amazon.com"),
    "microsoft": ("microsoft.com", "credly.com", "learn.microsoft.com"),
    "google": ("google.com", "credential.net", "credly.com", "cloud.google.com", "skills.google"),
    "ibm": ("ibm.com", "credly.com", "coursera.org"),
}


def _flag(code, severity, title, detail, evidence=None, related=None) -> dict:
    return {
        "code": code,
        "severity": severity,
        "title": title,
        "detail": detail,
        "evidence": evidence or [],
        "related_user_ids": [str(r) for r in (related or [])],
    }


def _normalize_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\+\#\.]+", (text or "").lower())


def shingles(text: str, size: int = SHINGLE_WORDS) -> frozenset:
    words = _normalize_words(text)
    if len(words) < size:
        return frozenset()
    return frozenset(" ".join(words[i : i + size]) for i in range(len(words) - size + 1))


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _host(url: str | None) -> str:
    if not url:
        return ""
    parsed = urlparse(url if "//" in url else f"//{url}")
    return (parsed.netloc or "").lower().removeprefix("www.")


def _normalize_url(url: str | None) -> str:
    if not url:
        return ""
    parsed = urlparse(url if "//" in url else f"//{url}")
    return f"{(parsed.netloc or '').lower().removeprefix('www.')}{(parsed.path or '').rstrip('/').lower()}"


def _placed(position: str | None) -> bool:
    return bool(position) and any(w in position.lower() for w in PLACEMENT_WORDS)


def profile_view(profile) -> dict:
    """Small, comparable summary of a profile used for cross-profile checks."""
    return {
        "user_id": profile.user_id,
        "github": (profile.github_username or "").strip().lower(),
        "portfolio": _normalize_url(profile.portfolio_url),
        "resume_len": len((profile.resume_text or "").strip()),
        "shingles": shingles(profile.resume_text or ""),
    }


def analyze(profile, others: list[dict], today: date | None = None) -> dict:
    """Check one profile. `others` are profile_view() dicts of every OTHER candidate."""
    today = today or date.today()
    flags: list[dict] = []
    skipped: list[str] = []

    skills = [s.lower() for s in (profile.skills or [])]
    gh = profile.github_stats or {}
    gh_synced = bool(profile.github_synced_at) and bool(gh)
    certificates = list(profile.certificates or [])
    hackathons = list(profile.hackathons or [])
    me = profile_view(profile)

    # ---- Across profiles --------------------------------------------------
    if me["github"]:
        same = [o["user_id"] for o in others if o["github"] == me["github"]]
        if same:
            flags.append(_flag(
                "duplicate_github", "high", "GitHub account shared with another candidate",
                "Another candidate lists the same GitHub username. One of the two may not be the owner.",
                [f"GitHub username: @{me['github']}"], same,
            ))
    if me["portfolio"]:
        same = [o["user_id"] for o in others if o["portfolio"] == me["portfolio"]]
        if same:
            flags.append(_flag(
                "duplicate_portfolio", "medium", "Portfolio link shared with another candidate",
                "Another candidate lists the same portfolio URL.",
                [f"Portfolio: {profile.portfolio_url}"], same,
            ))
    if me["resume_len"] >= MIN_RESUME_CHARS:
        best, best_ids = 0.0, []
        for o in others:
            if o["resume_len"] < MIN_RESUME_CHARS:
                continue
            sim = jaccard(me["shingles"], o["shingles"])
            if sim > best:
                best, best_ids = sim, [o["user_id"]]
            elif sim == best and sim > 0:
                best_ids.append(o["user_id"])
        if best >= RESUME_OVERLAP_MEDIUM:
            flags.append(_flag(
                "resume_overlap", "high" if best >= RESUME_OVERLAP_HIGH else "medium",
                "Resume text closely matches another candidate's",
                "A large share of this resume's wording also appears in another candidate's resume.",
                [f"{round(best * 100)}% of 5-word phrases are shared"], best_ids,
            ))
    else:
        skipped.append("Resume comparison skipped: no resume text (or too short).")

    # ---- Certificates -----------------------------------------------------
    no_url = [c.name for c in certificates if not c.credential_url]
    if certificates and no_url:
        flags.append(_flag(
            "unverifiable_certificates", "info", "Certificates without a credential link",
            "These certificates have no link a recruiter can open to verify them.",
            [f"{len(no_url)} of {len(certificates)} certificates have no link"] + no_url[:5],
        ))

    seen, dupes = set(), []
    for c in certificates:
        key = ((c.name or "").strip().lower(), (c.issuer or "").strip().lower())
        if key in seen:
            dupes.append(c.name)
        seen.add(key)
    if dupes:
        flags.append(_flag(
            "duplicate_certificates", "low", "Same certificate listed more than once",
            "The same certificate name and issuer appear twice.", dupes[:5],
        ))

    mismatches = []
    for c in certificates:
        host = _host(c.credential_url)
        issuer = (c.issuer or "").lower()
        if not host:
            continue
        for key, domains in ISSUER_DOMAINS.items():
            if key in issuer:
                if not any(host == d or host.endswith("." + d) for d in domains):
                    mismatches.append(f"{c.name}: issuer '{c.issuer}' but link points to {host}")
                break
    if mismatches:
        flags.append(_flag(
            "issuer_domain_mismatch", "medium", "Certificate link does not match its issuer",
            "The credential link is on a website that does not belong to the stated issuer.",
            mismatches[:5],
        ))

    dated = sorted(c.issue_date for c in certificates if c.issue_date)
    if dated:
        same_day = max((dated.count(d) for d in set(dated)), default=0)
        n, days = BULK_CERTS_WITHIN_DAYS
        window = max(
            (sum(1 for d2 in dated if 0 <= (d2 - d1).days <= days) for d1 in dated), default=0
        )
        if same_day >= BULK_CERTS_SAME_DAY or window >= n:
            flags.append(_flag(
                "bulk_certificates", "low", "Many certificates issued almost at once",
                "A burst of certificates in a very short time can mean quick-completion courses; "
                "worth checking how much each one proves.",
                [f"{max(same_day, window)} certificates within a few days"],
            ))

    # ---- Hackathons -------------------------------------------------------
    future = [f"Certificate '{c.name}' dated {c.issue_date}" for c in certificates
              if c.issue_date and c.issue_date > today]
    future += [f"Hackathon '{h.name}' dated {h.event_date}" for h in hackathons
               if h.event_date and h.event_date > today]
    if future:
        flags.append(_flag(
            "future_dates", "medium", "Entry dated in the future",
            "An entry is dated after today, which should not be possible for a completed achievement.",
            future[:5],
        ))

    by_project: dict[str, list] = {}
    for h in hackathons:
        name = (h.project_name or "").strip().lower()
        if name:
            by_project.setdefault(name, []).append(h)
    reused = [
        f"'{hs[0].project_name}' claimed at {len(hs)} events: " + ", ".join(h.name for h in hs)
        for hs in by_project.values()
        if sum(1 for h in hs if _placed(h.position)) >= 2
    ]
    if reused:
        flags.append(_flag(
            "reused_winning_project", "medium", "Same project listed as a winner at several events",
            "One project is claimed to have placed at more than one event.", reused[:3],
        ))

    # ---- Skills against GitHub ---------------------------------------------
    evidence_items = len(certificates) + len(hackathons)
    if len(skills) >= SKILL_INFLATION_COUNT:
        repos = gh.get("original_repo_count", 0) if gh_synced else None
        if (repos is not None and repos <= 3 and evidence_items <= 1) or (
            repos is None and evidence_items == 0
        ):
            flags.append(_flag(
                "skill_inflation", "medium" if repos is not None else "low",
                "Very long skill list with little supporting evidence",
                "Many skills are listed, but there are few repositories, certificates or hackathons behind them.",
                [f"{len(skills)} skills", f"{evidence_items} certificates and hackathons"]
                + ([f"{repos} original GitHub repositories"] if repos is not None else []),
            ))

    if gh_synced:
        claimed = [s for s in skills if s in LANGUAGE_SKILLS]
        used = set((gh.get("language_breakdown") or {}).keys()) | set(gh.get("top_languages") or [])
        unsupported = [s for s in claimed if not (LANGUAGE_SKILLS[s] & used)]
        repos = gh.get("original_repo_count", 0)
        if repos >= 3 and len(claimed) >= 3 and len(unsupported) >= 3:
            flags.append(_flag(
                "language_mismatch", "medium" if len(unsupported) >= 4 and repos >= 5 else "low",
                "Claimed languages do not appear on GitHub",
                "None of these languages show up in the public repositories. Work may be in private "
                "repositories, so treat this as a question to ask, not a conclusion.",
                [f"Not on GitHub: {', '.join(unsupported)}",
                 f"GitHub languages: {', '.join(sorted(used)) or 'none'}"],
            ))

        if (gh.get("account_age_days", 10**6) < YOUNG_ACCOUNT_DAYS
                and gh.get("total_stars", 0) >= STARS_FOR_YOUNG_ACCOUNT):
            flags.append(_flag(
                "star_anomaly", "medium", "Many stars on a very new GitHub account",
                "Popularity this fast on a new account can be genuine, but is also what purchased or "
                "exchanged stars look like.",
                [f"Account age: {gh.get('account_age_days')} days", f"Stars: {gh.get('total_stars')}"],
            ))

        if gh.get("forked_repo_count", 0) >= 5 and gh.get("original_repo_count", 0) <= 1:
            flags.append(_flag(
                "fork_heavy", "low", "GitHub activity is mostly forks",
                "Almost all repositories are copies of other people's projects.",
                [f"{gh.get('forked_repo_count')} forks, {gh.get('original_repo_count')} original"],
            ))
    else:
        skipped.append("GitHub checks skipped: GitHub is not synced for this profile.")

    # ---- Resume wording ----------------------------------------------------
    text = (profile.resume_text or "").lower()
    if text:
        stuffed = []
        for skill in set(skills):
            count = len(re.findall(rf"(?<![a-z0-9]){re.escape(skill)}(?![a-z0-9])", text))
            if count >= KEYWORD_REPEAT:
                stuffed.append(f"'{skill}' appears {count} times")
        if stuffed:
            flags.append(_flag(
                "keyword_stuffing", "low", "Skill keywords repeated unusually often",
                "Repeating a keyword many times is a common way to game automated resume filters.",
                stuffed[:5],
            ))

    points = sum(SEVERITY_POINTS[f["severity"]] for f in flags)
    priority = next(label for floor, label in PRIORITY_BANDS if points >= floor)
    order = {"high": 0, "medium": 1, "low": 2, "info": 3}
    flags.sort(key=lambda f: order[f["severity"]])
    return {"priority": priority, "points": points, "flags": flags, "skipped": skipped}