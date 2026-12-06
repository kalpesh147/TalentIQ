# TalentIQ project state

Hand-written status for starting a fresh chat. Facts about the code live in
`PROJECT_MAP.md` (generated: `cd backend && python -m scripts.project_map`).
Last updated 2026-12-06.

## Who and what
- Solo final-year BTech CSE(AI) student, VIT Pune. 9-credit Major Project, guide Sandip Bobade.
- FF-180 is a guiding scope document, not a strict spec. About 7 weeks left (from 2026-12-06).
- Working style: complete files, one at a time; honest assessment; short prompts; every module
  tested through the frontend before `git add`, `commit`, `push`. Quality over quantity.
- Windows + PowerShell + VS Code. Repo: github.com/kalpesh147/TalentIQ (Public for now).

## Stack
FastAPI (async) + SQLAlchemy 2 + asyncpg + Alembic. Postgres 16 + pgvector (Docker, host port 5433), Redis.
JWT auth, roles candidate / recruiter / admin. React + TS + Tailwind (CSS-variable tokens), one
react-three-fiber hero. Groq free tier for LLM (8K tokens/min, 200K/day): use it only where needed.
Embeddings: fastembed 0.9.1 (pinned), BAAI/bge-small-en-v1.5, 384 dims, models_cache/ (gitignored).
Start each session with `docker compose up -d`.

## Done and tested through the UI
- Auth, candidate profile, resume upload + skill parsing, GitHub sync, certificates, hackathons.
- Talent Score: rule-based, 7 dimensions, no LLM, with evidence and confidence.
- Recruiter: candidate list/filter, candidate detail, natural-language Copilot (Groq translates the
  sentence to filters, search is deterministic, keyword fallback).
- Jobs: recruiter create/edit/close, unrecognised-skill warning, ranked matches, stage changes.
- Candidate: browse open jobs with match %, skill gap, apply, My Applications with stage progress.

## Matching design (backend/app/services/matching.py)
match % = required skills 45% + semantic 30% + nice-to-have 10% + Talent Score 15%.
Weights are rescaled when a part is missing. No required skill matched caps the match at 45.
Cosine rescaled with floor 0.45 and ceiling 0.85. Implied skills (IMPLIED_BY): deep learning,
tensorflow, pytorch, scikit-learn or keras credit "machine learning"; pytorch, tensorflow or keras
credit "deep learning". Credited skills are returned as `implied_required` and drawn dashed.
Everything is computed live per request; embeddings are cached by content hash.
All weights and calibration are starting values, NOT yet tuned on labeled data.

## Plan (agreed order)
1. Finish jobs: label fix, this doc, clean placeholder data.
2. Evaluation set for matching: ~30 labeled candidate-job pairs, keyword-only vs hybrid, tune weights.
3. Hiring analytics (funnel, skill demand vs supply, score distributions).
4. Fraud detection: rule-based, explainable flags with evidence.
5. Skill verification + AI interview (Groq questions, rubric scoring, feeds Talent Score).
6. Team analytics, orchestration, final evaluation and report. PPT analyzer last, may be cut.

## Known issues and housekeeping
- Demo candidates have invented data. Never click Sync GitHub on them.
- kalpesh@example.com has a friend's GitHub (@aaryad10) and placeholder AWS / Smart India
  Hackathon entries: clean before any demo or evaluation.
- Delete the old Groq key in the Groq console. Consider making the repo Private.
- Optional: missing-required-skill penalty in matching (decide after the evaluation set exists).
- Nobody is notified when they match or when a stage changes.
- Recruiters see every candidate in the job ranking, not only applicants (Applicants only toggle).