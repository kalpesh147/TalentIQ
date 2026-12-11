# TalentIQ project state

Hand-written status for starting a fresh chat. Facts about the code live in
`PROJECT_MAP.md` (generated: `cd backend && python -m scripts.project_map`).
Last updated 2026-12-11.

## Who and what
- Solo final-year BTech CSE(AI) student, VIT Pune. 9-credit Major Project, guide Sandip Bobade.
- FF-180 is a guiding scope document, not a strict spec. About 6 weeks left (from 2026-12-11).
- Working style: complete files; honest assessment, not reassurance; short prompts; every module
  tested through the frontend before `git add`, `commit`, `push` (the user runs git himself).
  Quality over quantity: a module is either built properly or left out.
- Windows + PowerShell + VS Code. Repo: github.com/kalpesh147/TalentIQ (Public for now).

## Stack
FastAPI (async) + SQLAlchemy 2 + asyncpg + Alembic. Postgres 16 + pgvector (Docker, host port 5433).
Redis is in docker-compose and config but the app does not use it (no redis package): leave it out
of any deployment. JWT auth, roles candidate / recruiter / admin. React + TS + Tailwind
(CSS-variable tokens), one react-three-fiber hero. Groq free tier for LLM (8K tokens/min, 200K/day):
used only for the Copilot query parser and the skill-quiz generator.
Embeddings: fastembed 0.9.1 (pinned), BAAI/bge-small-en-v1.5, 384 dims, models_cache/ (gitignored).
Start each local session with `docker compose up -d`. Lint: `npx tsc -b` and `npx eslint .` are clean.

## Done and tested through the UI
- Auth, candidate profile, resume upload + skill parsing, GitHub sync, certificates, hackathons.
- Talent Score: rule-based, 7 dimensions, no LLM, with evidence and confidence per dimension.
- Recruiter: candidate list/filter, candidate detail, natural-language Copilot (Groq translates the
  sentence to filters, search is deterministic, keyword fallback).
- Jobs: recruiter create/edit/close, unrecognised-skill warning, ranked matches, stage changes.
  Candidate: browse open jobs with match %, skill gap, apply, My Applications with stage progress.
- Matching evaluation (backend/eval, `python -m eval.run_eval`, results in eval/RESULTS.md).
- Hiring analytics (`/analytics`): funnel, skill demand vs supply, score distribution, per-job stats.
- Profile integrity (`/integrity`, panel on candidate detail and on the candidate's own dashboard).
- Skill verification (`/verify`): AI-written quizzes and a coding test; recruiters see verified badges.

## Matching design (backend/app/services/matching.py)
match % = required skills 45% + semantic 30% + nice-to-have 10% + Talent Score 0%.
Weights are rescaled when a part is missing. Talent Score is still computed and shown separately.
No required skill matched caps the match at 45. Coverage penalty 0.5:
percent *= 1 - 0.5 * (1 - required coverage). Cosine rescaled with floor 0.45 and ceiling 0.85.
Implied skills (IMPLIED_BY): deep learning, tensorflow, pytorch, scikit-learn or keras credit
"machine learning"; pytorch, tensorflow or keras credit "deep learning". Credited skills come back
as `implied_required` and are drawn dashed. Computed live per request; embeddings cached by hash.

## Matching evaluation (what to claim in the report)
Synthetic data: 20 candidates x 10 jobs = 200 pairs, human labels 0/1/2. Metrics: NDCG@5, P@3,
pairwise accuracy, a calibration table, leave-one-job-out cross-validation for tuned weights.
- keyword-only NDCG@5 0.937, hybrid 0.914, semantic-only 0.861. Pairwise: hybrid 0.942, keyword 0.936.
- Claim "comparable to keyword matching on clean skill lists", NOT "better". The hybrid's advantage
  should appear on messy real profiles, which this data does not cover.
- Talent Score removed from the match % because calibration was worse with it (label-2 average 79
  vs 87) and ranking did not change. Coverage penalty kept because calibration improves (non-fits
  scored 50%+: 5% without it, 2% with it); ranking metrics are blind to this.
- Known limitation to document: Aman Verma (GenAI developer) gets 30% for AI/ML Engineer, label 2;
  Vikram Joshi 55%, label 2. Cause: exact skill-name matching. Future work: soft matching with
  skill-name embeddings.
- Weights were not tuned further: tuned weights did not beat shipped defaults cross-validated.

## Hiring analytics (backend/app/services/analytics.py)
Pure functions. Funnel counts "current stage or beyond"; rejections shown separately (the stage a
rejection happened at is not recorded). Skill demand = open jobs requiring the skill; supply =
candidates listing or implying it; "scarce" below 20% supply.

## Profile integrity (backend/app/services/fraud.py)
Rule-based, explainable, produces a "review priority" (none / low / medium / high), never a fraud
probability. Rules: GitHub account shared with another candidate, resume text overlap with another
candidate, skill-list inflation, young account with many stars, keyword stuffing, certificates
without a link. Tested only on 21 planted cases (scripts/test_fraud.py), not on real data. A flag is
a question to ask, not proof. Candidates see their own flags with other people's identity removed.

## Skill verification (backend/app/api/routes/assessments.py)
- Quiz: Groq writes 7 multiple-choice questions for one skill on the candidate's profile, a second
  blind call answers them without the key, questions where the two disagree are dropped, 5 are
  kept. Grading is an answer-key comparison. 80% (4 of 5) verifies the skill. Best score per skill is
  kept. Limit 3 attempts per skill per day. Weak point: both calls can make the same mistake.
- Coding test: 2 of 9 hand-written Python problems, chosen at random, avoiding ones already seen.
  Fixed tests plus 3 generated hidden tests per problem (expected values from a reference solution).
  Score = share of tests passed. 3 attempts per day.
- Runner (services/code_runner.py): separate process, 5 s timeout, CPU/memory limits on Linux/macOS
  only (not on Windows), no file writes, restricted imports and builtins. NOT a security boundary.
  Production would need containers (Judge0, `docker run --network none`) and proctoring.
- Talent Score effect: verified skills add up to +15 to coding ability (full at 3 skills); best coding
  result adds up to +25 to problem solving. Bonuses can only raise a dimension, capped at 100.
- Stored in `skill_assessments` and summarised on `candidate_profiles.verification` (JSONB).

## Decisions
- Team analytics is dropped (time). PPT analyzer is cut. Orchestration is undecided: keep only if
  it has a clear, demonstrable meaning. Remaining time goes to deployment, final evaluation, report.
- A fixed coding-problem bank can leak between candidates; generated tests and random selection
  reduce but do not remove this. Say so in the report.

## Deployment (started 2026-12-11)
Facts checked 2026-12-10/11 (free tiers change; recheck before committing):
- Render free web service: 512 MB RAM, sleeps after 15 min idle, about 1 min to wake, 750 h/month.
  Render free Postgres: 1 GB, expires after 30 days (+14 days grace). Too short for this project.
- Neon free: 1 GB per project, scales to zero after 5 min idle. Supabase free: 500 MB, project paused
  after 1 week of inactivity. pgvector support must be confirmed with `CREATE EXTENSION vector`.
- Static frontend: Cloudflare Pages / Netlify / Vercel (Vercel Hobby is non-commercial only).
Open risks: fastembed + FastAPI may not fit in 512 MB; uploaded resumes land on an ephemeral disk
(resume text is in the database, the file is not needed again); the code runner is a weak sandbox on
a public server; Groq free-tier limits; demo must not depend on a cold-starting free host.
Order of work:
1. Dockerfile + .dockerignore for the backend; bake the embedding model into the image.
2. Measure real memory: `docker run -m 512m` locally. This decides the host.
3. Production config: CORS from env, DEBUG off, refuse to start with the default JWT secret,
   feature flag for the coding test.
4. Database with pgvector (Neon first choice), `alembic upgrade head`, seed demo data, create admin.
5. Deploy backend and static frontend; SPA fallback; set VITE_API_URL.
6. Smoke-test every flow on the deployed URL; keep a local docker-compose demo and a recorded video
   as fallback for the final presentation.

## Known issues and housekeeping
- Demo candidates have invented data. Never click Sync GitHub on them. Seeded candidates all share
  the GitHub username `demo-account`, so every one is flagged High; give each a distinct username
  before any demo.
- kalpesh@example.com has a friend's GitHub (@aaryad10) and placeholder AWS / Smart India
  Hackathon entries: clean before any demo or evaluation.
- Delete the old Groq key in the Groq console and create a new one. Consider making the repo Private.
- Nobody is notified when they match or when a stage changes.
- Recruiters see every candidate in the job ranking, not only applicants (Applicants only toggle).