# Matching evaluation

Synthetic data: 20 candidates x 10 jobs = 200 pairs, labelled 0/1/2 by a human. Not real people.

## Mean over jobs

| Method | NDCG@5 | P@3 | Pairwise acc. |
|---|---|---|---|
| keyword | 0.937 | 0.50 | 0.936 |
| semantic | 0.861 | 0.47 | 0.910 |
| hybrid (shipped: no Talent Score, penalty 50%) | 0.914 | 0.53 | 0.942 |
| hybrid (tuned, cross-validated) | 0.907 | 0.50 | 0.914 |

## Experiments (each compared with the current default hybrid)

Explored on the same labels they are scored on, so treat a small gain as noise. Adopt one only if it wins clearly and on most jobs.

| Variant | NDCG@5 | P@3 | Pairwise acc. | Jobs better / worse than default |
|---|---|---|---|---|
| with Talent Score 15% (old default) | 0.914 | 0.53 | 0.945 | 0 / 0 |
| no coverage penalty | 0.914 | 0.53 | 0.940 | 0 / 0 |
| coverage penalty 30% | 0.914 | 0.53 | 0.940 | 0 / 0 |
| coverage penalty 70% | 0.914 | 0.53 | 0.940 | 0 / 0 |
| extended implied skills | 0.914 | 0.53 | 0.944 | 0 / 0 |

## Score calibration

Ranking metrics ignore the size of the percentages. A useful score is low for non-fits (label 0) and high for strong fits (label 2).

| Variant | Avg score, label 0 | label 1 | label 2 | Non-fits scored 50%+ |
|---|---|---|---|---|
| keyword | 15 | 49 | 87 | 3% |
| hybrid (shipped: no Talent Score, penalty 50%) | 17 | 47 | 87 | 2% |
| with Talent Score 15% (old default) | 18 | 43 | 79 | 1% |
| no coverage penalty | 28 | 58 | 90 | 5% |
| coverage penalty 30% | 22 | 51 | 88 | 3% |
| coverage penalty 70% | 13 | 42 | 86 | 1% |

## Per job (NDCG@5)

| Job | keyword | semantic | hybrid (shipped: no Talent Score, penalty 50%) | hybrid (tuned, cross-validated) |
|---|---|---|---|---|
| AI/ML Engineer | 0.887 | 0.744 | 0.799 | 0.770 |
| Full-stack Developer | 0.936 | 1.000 | 0.958 | 0.936 |
| Backend Engineer (Python) | 0.913 | 0.794 | 0.835 | 0.821 |
| Data Analyst | 0.938 | 0.931 | 0.931 | 0.931 |
| DevOps Engineer | 0.938 | 0.896 | 0.938 | 0.938 |
| Data Scientist | 1.000 | 0.820 | 0.919 | 0.919 |
| Frontend Developer | 1.000 | 1.000 | 1.000 | 1.000 |
| Generative AI Engineer | 0.826 | 0.826 | 0.826 | 0.826 |
| Java Backend Developer | 1.000 | 0.826 | 1.000 | 1.000 |
| Cloud Engineer | 0.931 | 0.777 | 0.938 | 0.931 |

## Weights

Shipped defaults: {'required_skills': 0.45, 'semantic': 0.3, 'nice_to_have': 0.1, 'talent_score': 0.0}

Best on all jobs (in-sample, so optimistic): {'required_skills': 0.55, 'semantic': 0.2, 'nice_to_have': 0.0, 'talent_score': 0.25}

## Largest disagreements (hybrid vs label)

| Job | Candidate | Hybrid % | Label |
|---|---|---|---|
| AI/ML Engineer | Aman Verma | 30 | 2 |
| Data Scientist | Rohan Desai | 63 | 0 |
| Cloud Engineer | Sneha Patil | 56 | 0 |
| Full-stack Developer | Arjun Nair | 15 | 1 |
| Full-stack Developer | Harsh Pandey | 92 | 1 |
| Data Analyst | Rohan Desai | 51 | 0 |
| DevOps Engineer | Sneha Patil | 47 | 0 |
| DevOps Engineer | Harsh Pandey | 23 | 1 |
| Data Analyst | Aditi Rao | 24 | 1 |
| AI/ML Engineer | Vikram Joshi | 55 | 2 |
