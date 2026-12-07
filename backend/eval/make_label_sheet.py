"""Write eval/labels.csv for a human to fill in, keeping labels already given.

Run from the backend folder:  python -m eval.make_label_sheet

If labels.csv already exists, every label you filled is kept and only pairs
that are new (for example from newly added jobs) are left blank. A backup is
saved as labels.backup.csv before anything is rewritten.

Judge each blank pair as a recruiter would:
  2 = strong fit, would interview
  1 = partial fit, possible with some gap
  0 = not a fit for this role
Judge from the job and candidate text only, not from any score.
"""

import csv
import shutil

from eval.common import HERE, LABELS, load_dataset


def existing_labels() -> dict[tuple[str, str], str]:
    if not LABELS.exists():
        return {}
    with LABELS.open(newline="", encoding="utf-8-sig") as f:
        return {
            (r["job_id"], r["candidate_id"]): (r["label"] or "").strip()
            for r in csv.DictReader(f)
        }


def main() -> None:
    candidates, jobs = load_dataset()
    kept = existing_labels()
    if LABELS.exists():
        shutil.copy(LABELS, HERE / "labels.backup.csv")

    blanks = 0
    with LABELS.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "job_id", "candidate_id", "label",
                "job_title", "job_required", "job_nice",
                "candidate", "headline", "skills", "bio",
            ]
        )
        for job in jobs:
            for c in candidates:
                label = kept.get((job.id, c.id), "")
                blanks += label == ""
                w.writerow(
                    [
                        job.id, c.id, label,
                        job.title, ", ".join(job.required_skills),
                        ", ".join(job.nice_to_have_skills),
                        c.name, c.headline, ", ".join(c.skills), c.bio,
                    ]
                )
    total = len(jobs) * len(candidates)
    print(f"Wrote {LABELS}: {total} pairs, {total - blanks} already labelled, {blanks} to fill.")


if __name__ == "__main__":
    main()