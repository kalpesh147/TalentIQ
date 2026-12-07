"""Compare ranking methods against human labels and write eval/RESULTS.md.

Run from the backend folder:  python -m eval.run_eval

Methods
  keyword   skill overlap only (the no-embeddings baseline)
  semantic  embedding similarity only
  hybrid    the shipped formula with its default weights
  tuned     weights chosen by grid search, scored with leave-one-job-out
            cross-validation so the tuned number is never measured on the
            job it was tuned on

Metrics per job, then averaged
  NDCG@5            how close the top 5 is to the ideal order (1.0 = perfect)
  Precision@3       share of the top 3 labelled 2 (strong fit)
  Pairwise accuracy share of (better, worse) candidate pairs ordered correctly
"""

import asyncio
import csv
import itertools
import math
from collections import defaultdict

from eval.common import HERE, LABELS, load_dataset, score_all
import app.services.matching as matching
from app.services.matching import COVERAGE_PENALTY, IMPLIED_BY, NO_REQUIRED_MATCH_CAP, WEIGHTS

# Experiment: more implied-skill rules. Evaluated by temporarily patching the
# matching module, so production code only changes if this clearly wins.
EXTENDED_IMPLIED = {**IMPLIED_BY, "nlp": {"llm", "generative ai", "hugging face", "rag"}}

NAMES = ("required_skills", "semantic", "nice_to_have", "talent_score")


def read_labels() -> dict[tuple[str, str], int]:
    labels = {}
    with LABELS.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            raw = (row["label"] or "").strip()
            if raw not in {"0", "1", "2"}:
                raise SystemExit(
                    f"labels.csv: missing or invalid label for {row['job_id']} / "
                    f"{row['candidate_id']} ({row['candidate']}). Use 0, 1 or 2."
                )
            labels[(row["job_id"], row["candidate_id"])] = int(raw)
    return labels


def combine(row: dict, weights: dict, penalty: float = COVERAGE_PENALTY) -> int:
    """Rebuild the shipped score from stored components, with other weights or
    another coverage penalty. Rounded to a whole percent like production, so
    ties behave the same way and comparisons are fair."""
    comps = row["components"]
    total = sum(weights[n] for n in comps)
    if total <= 0:
        return 0
    percent = sum(weights[n] * c["score"] for n, c in comps.items()) / total
    if "required_skills" in comps:
        coverage = comps["required_skills"]["score"] / 100
        percent *= 1 - penalty * (1 - coverage)
    if row["has_required"] and not row["matched_required"]:
        percent = min(percent, NO_REQUIRED_MATCH_CAP)
    return round(percent)


def with_penalty(row: dict, strength: float) -> int:
    """The shipped weights with a different coverage penalty (0 = none)."""
    return combine(row, WEIGHTS, penalty=strength)


OLD_WEIGHTS = {"required_skills": 0.45, "semantic": 0.30, "nice_to_have": 0.10, "talent_score": 0.15}


def with_talent(row: dict) -> float:
    """The earlier weights, where Talent Score counted for 15% of the match."""
    return combine(row, OLD_WEIGHTS)


def calibration(by_job: dict, score_of) -> dict:
    """Do the percentages mean something? Average score per label, and how many
    clear non-fits (label 0) still get 50% or more."""
    by_label = defaultdict(list)
    for rows in by_job.values():
        for r in rows:
            by_label[r["label"]].append(score_of(r))
    mean = {l: sum(v) / len(v) for l, v in by_label.items()}
    zeros = by_label[0]
    return {
        "mean0": mean.get(0, 0.0),
        "mean1": mean.get(1, 0.0),
        "mean2": mean.get(2, 0.0),
        "zero_over_50": sum(1 for x in zeros if x >= 50) / len(zeros) if zeros else 0.0,
    }


def ndcg_at(ranked_labels: list[int], k: int) -> float:
    def dcg(ls):
        return sum((2**l - 1) / math.log2(i + 2) for i, l in enumerate(ls[:k]))

    ideal = dcg(sorted(ranked_labels, reverse=True))
    return dcg(ranked_labels) / ideal if ideal else 0.0


def pairwise_accuracy(scored: list[tuple[float, int]]) -> float:
    good = total = 0.0
    for (sa, la), (sb, lb) in itertools.combinations(scored, 2):
        if la == lb:
            continue
        total += 1
        if sa == sb:
            good += 0.5
        elif (sa > sb) == (la > lb):
            good += 1
    return good / total if total else 1.0


def evaluate(by_job: dict, score_of) -> dict:
    """score_of(row) -> number. Returns per-job metrics and their means."""
    per_job = {}
    for job_id, rows in by_job.items():
        scored = sorted(
            ((score_of(r), r["label"], r["candidate_id"]) for r in rows),
            key=lambda t: (-t[0], t[2]),
        )
        labels_ranked = [lab for _, lab, _ in scored]
        top3 = labels_ranked[:3]
        per_job[job_id] = {
            "ndcg5": ndcg_at(labels_ranked, 5),
            "p3": sum(1 for l in top3 if l == 2) / 3,
            "pair": pairwise_accuracy([(s, l) for s, l, _ in scored]),
        }
    mean = {k: sum(v[k] for v in per_job.values()) / len(per_job) for k in ("ndcg5", "p3", "pair")}
    return {"per_job": per_job, "mean": mean}


def weight_grid(step: float = 0.05):
    n = round(1 / step)
    for a in range(n + 1):
        for b in range(n + 1 - a):
            for c in range(n + 1 - a - b):
                d = n - a - b - c
                yield dict(zip(NAMES, (a * step, b * step, c * step, d * step), strict=True))


def distance_from_default(w: dict) -> float:
    return sum(abs(w[n] - WEIGHTS[n]) for n in NAMES)


def best_weights(by_job: dict, job_ids: list[str]) -> dict:
    subset = {j: by_job[j] for j in job_ids}
    best, best_key = None, None
    for w in weight_grid():
        ndcg = evaluate(subset, lambda r, w=w: combine(r, w))["mean"]["ndcg5"]
        # Highest NDCG; ties go to the weights closest to the shipped defaults.
        key = (round(ndcg, 6), -distance_from_default(w))
        if best_key is None or key > best_key:
            best, best_key = w, key
    return best


def fmt(m: dict) -> str:
    return f"{m['ndcg5']:.3f} | {m['p3']:.2f} | {m['pair']:.3f}"


async def main() -> None:
    candidates, jobs = load_dataset()
    names = {c.id: c.name for c in candidates}
    titles = {j.id: j.title for j in jobs}
    labels = read_labels()

    rows = await score_all(candidates, jobs)
    by_job = defaultdict(list)
    for r in rows:
        r["label"] = labels[(r["job_id"], r["candidate_id"])]
        by_job[r["job_id"]].append(r)
    job_ids = list(by_job)

    results = {
        "keyword": evaluate(by_job, lambda r: r["keyword"]),
        "semantic": evaluate(by_job, lambda r: r["semantic"]),
        "hybrid (shipped: no Talent Score, penalty 50%)": evaluate(by_job, lambda r: r["hybrid"]),
    }

    # Experiments, each judged against the default hybrid.
    experiments = {
        "with Talent Score 15% (old default)": evaluate(by_job, with_talent),
        "no coverage penalty": evaluate(by_job, lambda r: with_penalty(r, 0.0)),
        "coverage penalty 30%": evaluate(by_job, lambda r: with_penalty(r, 0.3)),
        "coverage penalty 70%": evaluate(by_job, lambda r: with_penalty(r, 0.7)),
    }
    original = matching.IMPLIED_BY
    matching.IMPLIED_BY = EXTENDED_IMPLIED
    try:
        rows_ext = await score_all(candidates, jobs)
    finally:
        matching.IMPLIED_BY = original
    by_job_ext = defaultdict(list)
    for r in rows_ext:
        r["label"] = labels[(r["job_id"], r["candidate_id"])]
        by_job_ext[r["job_id"]].append(r)
    experiments["extended implied skills"] = evaluate(by_job_ext, lambda r: r["hybrid"])

    # Leave-one-job-out: tune on the other jobs, score on the held-out one.
    held_out = {}
    for j in job_ids:
        w = best_weights(by_job, [x for x in job_ids if x != j])
        held_out[j] = evaluate({j: by_job[j]}, lambda r, w=w: combine(r, w))["per_job"][j]
    mean_tuned = {k: sum(v[k] for v in held_out.values()) / len(held_out) for k in ("ndcg5", "p3", "pair")}
    results["hybrid (tuned, cross-validated)"] = {"per_job": held_out, "mean": mean_tuned}

    all_best = best_weights(by_job, job_ids)

    out = ["# Matching evaluation", ""]
    out.append(
        f"Synthetic data: {len(candidates)} candidates x {len(jobs)} jobs = {len(rows)} pairs, "
        "labelled 0/1/2 by a human. Not real people."
    )
    out += ["", "## Mean over jobs", "", "| Method | NDCG@5 | P@3 | Pairwise acc. |", "|---|---|---|---|"]
    for name, res in results.items():
        out.append(f"| {name} | {fmt(res['mean'])} |")

    out += ["", "## Experiments (each compared with the current default hybrid)", "",
            "Explored on the same labels they are scored on, so treat a small gain as noise. "
            "Adopt one only if it wins clearly and on most jobs.", "",
            "| Variant | NDCG@5 | P@3 | Pairwise acc. | Jobs better / worse than default |", "|---|---|---|---|---|"]
    base = results["hybrid (shipped: no Talent Score, penalty 50%)"]["per_job"]
    for name, res in experiments.items():
        better = sum(1 for j in job_ids if res["per_job"][j]["ndcg5"] > base[j]["ndcg5"] + 1e-9)
        worse = sum(1 for j in job_ids if res["per_job"][j]["ndcg5"] < base[j]["ndcg5"] - 1e-9)
        out.append(f"| {name} | {fmt(res['mean'])} | {better} / {worse} |")

    cal_rows = {
        "keyword": lambda r: r["keyword"],
        "hybrid (shipped: no Talent Score, penalty 50%)": lambda r: r["hybrid"],
        "with Talent Score 15% (old default)": with_talent,
        "no coverage penalty": lambda r: with_penalty(r, 0.0),
        "coverage penalty 30%": lambda r: with_penalty(r, 0.3),
        "coverage penalty 70%": lambda r: with_penalty(r, 0.7),
    }
    out += ["", "## Score calibration", "",
            "Ranking metrics ignore the size of the percentages. A useful score is low for "
            "non-fits (label 0) and high for strong fits (label 2).", "",
            "| Variant | Avg score, label 0 | label 1 | label 2 | Non-fits scored 50%+ |", "|---|---|---|---|---|"]
    for name, fn in cal_rows.items():
        c = calibration(by_job, fn)
        out.append(
            f"| {name} | {c['mean0']:.0f} | {c['mean1']:.0f} | {c['mean2']:.0f} | {c['zero_over_50']:.0%} |"
        )

    out += ["", "## Per job (NDCG@5)", "", "| Job | " + " | ".join(results) + " |", "|---|" + "---|" * len(results)]
    for j in job_ids:
        cells = " | ".join(f"{res['per_job'][j]['ndcg5']:.3f}" for res in results.values())
        out.append(f"| {titles[j]} | {cells} |")

    out += ["", "## Weights", "", f"Shipped defaults: {dict(WEIGHTS)}", "",
            f"Best on all jobs (in-sample, so optimistic): { {k: round(v, 2) for k, v in all_best.items()} }", ""]

    out += ["## Largest disagreements (hybrid vs label)", "",
            "| Job | Candidate | Hybrid % | Label |", "|---|---|---|---|"]
    errors = []
    for r in rows:
        expected = {0: 15, 1: 55, 2: 85}[r["label"]]
        errors.append((abs(r["hybrid"] - expected), r))
    for _, r in sorted(errors, key=lambda t: -t[0])[:10]:
        out.append(f"| {titles[r['job_id']]} | {names[r['candidate_id']]} | {r['hybrid']} | {r['label']} |")

    text = "\n".join(out) + "\n"
    (HERE / "RESULTS.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    asyncio.run(main())