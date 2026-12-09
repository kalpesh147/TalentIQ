"""Planted-case test for the integrity checks (no database needed).

Run from the backend folder:  python -m scripts.test_fraud

Each profile below is built to trigger exactly one kind of flag, plus clean
controls that must trigger none. The cases are synthetic: this proves the rules
fire when they should and stay quiet when they should, not how often real
profiles are inconsistent.
"""

from datetime import date
from types import SimpleNamespace as N

from app.services import fraud

TODAY = date(2026, 12, 8)
RESUME_A = (
    "Built a recommendation engine for an e-commerce platform using python and scikit-learn. "
    "Deployed the service with docker and monitored latency with simple dashboards. "
    "Led a team of four students during the college hackathon and presented the demo to judges. "
    "Wrote unit tests, set up continuous integration, and documented the api for other teams. "
) * 2
RESUME_B = (
    "Designed a hospital appointment scheduler with react and node.js, storing data in postgresql. "
    "Improved page load time by lazy loading components and caching api responses on the server. "
    "Mentored two juniors and ran weekly code reviews for the frontend team across the semester. "
    "Implemented role based access control and audited the login flow for common weaknesses. "
) * 2


def gh(repos=8, stars=10, age=1200, forks=0, langs=("Python",)):
    return {
        "original_repo_count": repos, "total_stars": stars, "account_age_days": age,
        "forked_repo_count": forks, "top_languages": list(langs),
        "language_breakdown": {l: 3 for l in langs},
    }


def prof(uid, **kw):
    base = dict(
        user_id=uid, skills=["python", "docker"], github_username=None, github_stats={},
        github_synced_at=None, portfolio_url=None, resume_text="", certificates=[], hackathons=[],
    )
    base.update(kw)
    return N(**base)


def cert(name, issuer="Coursera", url="https://coursera.org/verify/1", d=date(2025, 5, 1)):
    return N(name=name, issuer=issuer, credential_url=url, issue_date=d)


def hack(name, project="App", pos=None, d=date(2025, 6, 1)):
    return N(name=name, project_name=project, position=pos, event_date=d)


def codes(report):
    return {f["code"] for f in report["flags"]}


CASES = []  # (label, profile, others, expected codes subset, must_not codes)

clean = prof("clean", skills=["python", "react"], github_username="cleanuser", github_synced_at=True,
             github_stats=gh(langs=("Python", "JavaScript")), resume_text=RESUME_A,
             certificates=[cert("ML Course")], hackathons=[hack("Hack1", "Alpha", "Winner")])
other_clean = prof("o1", github_username="someone", resume_text=RESUME_B, portfolio_url="https://a.dev")

CASES += [
    ("clean control", clean, [fraud.profile_view(other_clean)], set(), {"high", "medium"}),
    ("shared github", prof("p1", github_username="Shared"), [fraud.profile_view(prof("p2", github_username="shared"))],
     {"duplicate_github"}, set()),
    ("shared portfolio", prof("p3", portfolio_url="https://www.me.dev/"),
     [fraud.profile_view(prof("p4", portfolio_url="http://me.dev"))], {"duplicate_portfolio"}, set()),
    ("copied resume", prof("p5", resume_text=RESUME_A + " Extra line added."),
     [fraud.profile_view(prof("p6", resume_text=RESUME_A))], {"resume_overlap"}, set()),
    ("different resumes", prof("p7", resume_text=RESUME_A), [fraud.profile_view(prof("p8", resume_text=RESUME_B))],
     set(), {"resume_overlap"}),
    ("future dates", prof("p9", certificates=[cert("Future", d=date(2027, 1, 1))],
                          hackathons=[hack("Later", d=date(2027, 3, 1))]), [], {"future_dates"}, set()),
    ("wrong issuer link", prof("p10", certificates=[cert("AWS SA", "Amazon", "https://fake-certs.example/aws")]),
     [], {"issuer_domain_mismatch"}, set()),
    ("right issuer link", prof("p11", certificates=[cert("AWS SA", "Amazon", "https://www.credly.com/badges/1")]),
     [], set(), {"issuer_domain_mismatch"}),
    ("no cert links", prof("p12", certificates=[cert("A", url=None), cert("B", url=None)]), [],
     {"unverifiable_certificates"}, {"issuer_domain_mismatch"}),
    ("duplicate certs", prof("p13", certificates=[cert("X"), cert("x")]), [], {"duplicate_certificates"}, set()),
    ("bulk certs", prof("p14", certificates=[cert(f"C{i}", d=date(2025, 3, 3)) for i in range(5)]), [],
     {"bulk_certificates"}, set()),
    ("reused winner", prof("p15", hackathons=[hack("H1", "Nova", "Winner"), hack("H2", "nova", "1st place")]), [],
     {"reused_winning_project"}, set()),
    ("reused but no wins", prof("p16", hackathons=[hack("H1", "Nova"), hack("H2", "Nova")]), [],
     set(), {"reused_winning_project"}),
    ("skill inflation", prof("p17", skills=[f"s{i}" for i in range(20)], github_synced_at=True,
                             github_stats=gh(repos=1)), [], {"skill_inflation"}, set()),
    ("long list but real evidence", prof("p18", skills=[f"s{i}" for i in range(20)], github_synced_at=True,
                                         github_stats=gh(repos=15), certificates=[cert("A"), cert("B")]),
     [], set(), {"skill_inflation"}),
    ("language mismatch", prof("p19", skills=["python", "java", "go", "rust", "c++"], github_synced_at=True,
                               github_stats=gh(repos=6, langs=("HTML",))), [], {"language_mismatch"}, set()),
    ("star anomaly", prof("p20", github_synced_at=True, github_stats=gh(stars=400, age=60)), [],
     {"star_anomaly"}, set()),
    ("old popular account", prof("p21", github_synced_at=True, github_stats=gh(stars=400, age=2000)), [],
     set(), {"star_anomaly"}),
    ("fork heavy", prof("p22", github_synced_at=True, github_stats=gh(repos=1, forks=9)), [], {"fork_heavy"}, set()),
    ("keyword stuffing", prof("p23", skills=["python"], resume_text="python " * 15 + "and a normal sentence."),
     [], {"keyword_stuffing"}, set()),
    ("no github -> skipped, not flagged", prof("p24", skills=["python", "java", "go"]), [], set(),
     {"language_mismatch", "star_anomaly"}),
]


def main() -> None:
    failures = 0
    for label, profile, others, expect, forbid in CASES:
        report = fraud.analyze(profile, others, today=TODAY)
        got = codes(report)
        ok = expect <= got and not (forbid & got) and (
            # the clean control must not reach Medium or High priority
            label != "clean control" or report["priority"] in ("None", "Low")
        )
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {label:<34} priority={report['priority']:<7} flags={sorted(got)}")
        if not ok:
            print(f"      expected {sorted(expect)}, must not have {sorted(forbid)}")
    print(f"\n{len(CASES) - failures}/{len(CASES)} cases passed")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()