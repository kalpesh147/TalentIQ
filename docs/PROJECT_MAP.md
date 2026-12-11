# Project map

Generated 2026-12-11 10:27 by `python -m scripts.project_map`.
Everything below is read from the code. Do not edit by hand; regenerate instead.

## API routes

39 endpoints, read from the app's OpenAPI schema.

| Method | Path | Tag | Summary |
|---|---|---|---|
| GET | `/` | meta | Root |
| POST | `/api/assessments/coding` | assessments | Start Coding |
| GET | `/api/assessments/coding/{attempt_id}` | assessments | Get Coding |
| POST | `/api/assessments/coding/{attempt_id}/run` | assessments | Run Coding |
| POST | `/api/assessments/coding/{attempt_id}/submit` | assessments | Submit Coding |
| GET | `/api/assessments/overview` | assessments | Overview |
| POST | `/api/assessments/quiz` | assessments | Start Quiz |
| POST | `/api/assessments/quiz/{attempt_id}/submit` | assessments | Submit Quiz |
| POST | `/api/auth/login` | auth | Login |
| GET | `/api/auth/me` | auth | Me |
| POST | `/api/auth/register` | auth | Register |
| POST | `/api/auth/token` | auth | Login For Docs |
| GET | `/api/candidate/jobs` | candidate-jobs | Browse Jobs |
| GET | `/api/candidate/jobs/applications/mine` | candidate-jobs | My Applications |
| GET | `/api/candidate/jobs/{job_id}` | candidate-jobs | Job Detail |
| POST | `/api/candidate/jobs/{job_id}/apply` | candidate-jobs | Apply |
| GET | `/api/profile/me` | profile | Get My Profile |
| PATCH | `/api/profile/me` | profile | Update My Profile |
| POST | `/api/profile/me/certificates` | profile | Add Certificate |
| DELETE | `/api/profile/me/certificates/{certificate_id}` | profile | Delete Certificate |
| POST | `/api/profile/me/github/sync` | profile | Sync Github |
| POST | `/api/profile/me/hackathons` | profile | Add Hackathon |
| DELETE | `/api/profile/me/hackathons/{hackathon_id}` | profile | Delete Hackathon |
| GET | `/api/profile/me/integrity` | integrity | My Integrity |
| POST | `/api/profile/me/resume` | profile | Upload Resume |
| GET | `/api/recruiter/analytics/overview` | recruiter-analytics | Overview |
| GET | `/api/recruiter/candidates` | recruiter | List Candidates |
| GET | `/api/recruiter/candidates/{user_id}` | recruiter | Get Candidate |
| POST | `/api/recruiter/copilot` | recruiter | Copilot Search |
| GET | `/api/recruiter/integrity` | integrity | List Integrity |
| GET | `/api/recruiter/integrity/{user_id}` | integrity | Candidate Integrity |
| GET | `/api/recruiter/jobs` | recruiter-jobs | List Jobs |
| POST | `/api/recruiter/jobs` | recruiter-jobs | Create Job |
| GET | `/api/recruiter/jobs/{job_id}` | recruiter-jobs | Get Job |
| PATCH | `/api/recruiter/jobs/{job_id}` | recruiter-jobs | Update Job |
| PATCH | `/api/recruiter/jobs/{job_id}/applications/{application_id}` | recruiter-jobs | Update Application Stage |
| GET | `/api/recruiter/jobs/{job_id}/matches` | recruiter-jobs | Job Matches |
| GET | `/api/score/me` | score | Get My Score |
| GET | `/health` | meta | Health |

Which roles may call each route is set in the router or handler code; this map does not list it.

## Database tables

### `applications`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | primary key |
| `job_id` | UUID | -> job_postings.id, required |
| `candidate_id` | UUID | -> users.id, required |
| `stage` | VARCHAR(20) | required |
| `created_at` | DATETIME | required |
| `updated_at` | DATETIME | required |

### `candidate_profiles`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | primary key |
| `user_id` | UUID | -> users.id, unique, required |
| `headline` | VARCHAR(200) |  |
| `bio` | TEXT |  |
| `location` | VARCHAR(120) |  |
| `portfolio_url` | VARCHAR(300) |  |
| `resume_file_path` | VARCHAR(500) |  |
| `resume_text` | TEXT |  |
| `skills` | ARRAY(VARCHAR) | required |
| `github_username` | VARCHAR(100) |  |
| `github_stats` | JSONB | required |
| `github_synced_at` | DATETIME |  |
| `linkedin_text` | TEXT |  |
| `verification` | JSONB | required |
| `created_at` | DATETIME | required |
| `updated_at` | DATETIME | required |

### `certificates`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | primary key |
| `profile_id` | UUID | -> candidate_profiles.id, required |
| `name` | VARCHAR(200) | required |
| `issuer` | VARCHAR(200) |  |
| `credential_url` | VARCHAR(500) |  |
| `issue_date` | DATE |  |
| `created_at` | DATETIME | required |

### `hackathons`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | primary key |
| `profile_id` | UUID | -> candidate_profiles.id, required |
| `name` | VARCHAR(200) | required |
| `project_name` | VARCHAR(200) |  |
| `position` | VARCHAR(100) |  |
| `description` | TEXT |  |
| `project_url` | VARCHAR(500) |  |
| `event_date` | DATE |  |
| `created_at` | DATETIME | required |

### `job_postings`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | primary key |
| `recruiter_id` | UUID | -> users.id, required |
| `title` | VARCHAR(200) | required |
| `description` | TEXT | required |
| `required_skills` | ARRAY(VARCHAR) | required |
| `nice_to_have_skills` | ARRAY(VARCHAR) | required |
| `experience_level` | VARCHAR(50) |  |
| `location` | VARCHAR(120) |  |
| `status` | VARCHAR(20) | required |
| `embedding` | VECTOR(384) |  |
| `embedding_hash` | VARCHAR(64) |  |
| `created_at` | DATETIME | required |
| `updated_at` | DATETIME | required |

### `profile_embeddings`

| Column | Type | Notes |
|---|---|---|
| `profile_id` | UUID | primary key, -> candidate_profiles.id |
| `embedding` | VECTOR(384) | required |
| `content_hash` | VARCHAR(64) | required |
| `updated_at` | DATETIME | required |

### `skill_assessments`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | primary key |
| `user_id` | UUID | -> users.id, required |
| `kind` | VARCHAR(20) | required |
| `subject` | VARCHAR(200) | required |
| `status` | VARCHAR(20) | required |
| `score` | INTEGER |  |
| `payload` | JSONB | required |
| `result` | JSONB | required |
| `created_at` | DATETIME | required |
| `completed_at` | DATETIME |  |

### `users`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | primary key |
| `email` | VARCHAR(255) | unique, required |
| `hashed_password` | VARCHAR(255) | required |
| `full_name` | VARCHAR(120) | required |
| `role` | ENUM(candidate, recruiter, admin) | required |
| `is_active` | BOOLEAN | required |
| `created_at` | DATETIME | required |
| `updated_at` | DATETIME | required |

## Frontend routes

Extracted from `App.tsx` with a regex:

| Path | Component |
|---|---|
| `/` | `LandingPage` |
| `/login` | `LoginPage` |
| `/register` | `RegisterPage` |
| `/dashboard` | `RoleHome` |
| `/profile` | `ProfilePage` |
| `/candidates/:id` | `CandidateDetailPage` |
| `/my-jobs` | `CandidateJobsPage` |
| `/my-jobs/:id` | `CandidateJobDetailPage` |
| `/my-applications` | `MyApplicationsPage` |
| `/verify` | `VerifyPage` |
| `/analytics` | `AnalyticsPage` |
| `/integrity` | `IntegrityPage` |
| `/jobs` | `JobsPage` |
| `/jobs/new` | `JobFormPage` |
| `/jobs/:id` | `JobMatchesPage` |
| `/jobs/:id/edit` | `JobFormPage` |
| `*` | `Navigate` |

## Files

### Backend app

43 files

```
backend/app/__init__.py  (0 lines)
backend/app/api/__init__.py  (0 lines)
backend/app/api/deps.py  (55 lines)
backend/app/api/routes/__init__.py  (0 lines)
backend/app/api/routes/assessments.py  (454 lines)
backend/app/api/routes/auth.py  (107 lines)
backend/app/api/routes/candidate_jobs.py  (171 lines)
backend/app/api/routes/github.py  (50 lines)
backend/app/api/routes/integrity.py  (95 lines)
backend/app/api/routes/profile.py  (149 lines)
backend/app/api/routes/recruiter.py  (250 lines)
backend/app/api/routes/recruiter_analytics.py  (108 lines)
backend/app/api/routes/recruiter_jobs.py  (246 lines)
backend/app/api/routes/resume.py  (78 lines)
backend/app/api/routes/score.py  (32 lines)
backend/app/core/__init__.py  (0 lines)
backend/app/core/config.py  (49 lines)
backend/app/core/database.py  (24 lines)
backend/app/core/security.py  (35 lines)
backend/app/main.py  (78 lines)
backend/app/models/__init__.py  (17 lines)
backend/app/models/assessment.py  (39 lines)
backend/app/models/embedding.py  (31 lines)
backend/app/models/job.py  (72 lines)
backend/app/models/profile.py  (93 lines)
backend/app/models/user.py  (45 lines)
backend/app/schemas/__init__.py  (0 lines)
backend/app/schemas/auth.py  (48 lines)
backend/app/schemas/job.py  (69 lines)
backend/app/schemas/profile.py  (64 lines)
backend/app/services/__init__.py  (0 lines)
backend/app/services/analytics.py  (102 lines)
backend/app/services/code_runner.py  (165 lines)
backend/app/services/coding_problems.py  (396 lines)
backend/app/services/copilot.py  (344 lines)
backend/app/services/embeddings.py  (133 lines)
backend/app/services/fraud.py  (321 lines)
backend/app/services/github_service.py  (87 lines)
backend/app/services/matching.py  (178 lines)
backend/app/services/quiz.py  (234 lines)
backend/app/services/resume_parser.py  (59 lines)
backend/app/services/skills.py  (95 lines)
backend/app/services/talent_score.py  (219 lines)
```

### Backend scripts

9 files

```
backend/scripts/__init__.py  (0 lines)
backend/scripts/create_admin.py  (80 lines)
backend/scripts/project_map.py  (193 lines)
backend/scripts/reparse_skills.py  (44 lines)
backend/scripts/seed_demo_candidates.py  (245 lines)
backend/scripts/test_embeddings.py  (42 lines)
backend/scripts/test_fraud.py  (129 lines)
backend/scripts/test_matching.py  (62 lines)
backend/scripts/test_runner.py  (93 lines)
```

### Frontend src

48 files

```
frontend/src/api/analytics.ts  (49 lines)
frontend/src/api/assessments.ts  (130 lines)
frontend/src/api/auth.ts  (17 lines)
frontend/src/api/candidateJobs.ts  (58 lines)
frontend/src/api/integrity.ts  (47 lines)
frontend/src/api/jobs.ts  (101 lines)
frontend/src/api/profile.ts  (51 lines)
frontend/src/api/recruiter.ts  (88 lines)
frontend/src/api/score.ts  (7 lines)
frontend/src/App.tsx  (48 lines)
frontend/src/components/AnimatedNumber.tsx  (17 lines)
frontend/src/components/AuthBackground.tsx  (16 lines)
frontend/src/components/CodingRunner.tsx  (253 lines)
frontend/src/components/DashboardLayout.tsx  (140 lines)
frontend/src/components/IntegrityPanel.tsx  (92 lines)
frontend/src/components/integrityTone.ts  (10 lines)
frontend/src/components/matchTone.ts  (5 lines)
frontend/src/components/ProtectedRoute.tsx  (7 lines)
frontend/src/components/QuizRunner.tsx  (191 lines)
frontend/src/components/RadialProgress.tsx  (49 lines)
frontend/src/components/RichText.tsx  (40 lines)
frontend/src/components/ScoreCard.tsx  (129 lines)
frontend/src/components/three/HeroCanvas.tsx  (22 lines)
frontend/src/components/three/NetworkGraph.tsx  (77 lines)
frontend/src/index.css  (65 lines)
frontend/src/lib/apiClient.ts  (24 lines)
frontend/src/main.tsx  (10 lines)
frontend/src/pages/AnalyticsPage.tsx  (218 lines)
frontend/src/pages/CandidateDetailPage.tsx  (312 lines)
frontend/src/pages/CandidateJobDetailPage.tsx  (160 lines)
frontend/src/pages/CandidateJobsPage.tsx  (84 lines)
frontend/src/pages/DashboardPage.tsx  (200 lines)
frontend/src/pages/IntegrityPage.tsx  (64 lines)
frontend/src/pages/JobFormPage.tsx  (166 lines)
frontend/src/pages/JobMatchesPage.tsx  (199 lines)
frontend/src/pages/JobsPage.tsx  (110 lines)
frontend/src/pages/LandingPage.tsx  (129 lines)
frontend/src/pages/LoginPage.tsx  (102 lines)
frontend/src/pages/MyApplicationsPage.tsx  (80 lines)
frontend/src/pages/ProfilePage.tsx  (584 lines)
frontend/src/pages/RecruiterDashboardPage.tsx  (431 lines)
frontend/src/pages/RegisterPage.tsx  (143 lines)
frontend/src/pages/RoleHome.tsx  (8 lines)
frontend/src/pages/VerifyPage.tsx  (117 lines)
frontend/src/store/authStore.ts  (22 lines)
frontend/src/types/auth.ts  (28 lines)
frontend/src/types/profile.ts  (65 lines)
frontend/src/types/score.ts  (14 lines)
```

## Alembic migrations

5 files

```
4ee22e931694_make_github_synced_at_timezone_aware.py
a7d3f1c2b9e4_add_skill_assessments.py
c4ebe93dffd3_add_jobs_applications_and_profile_.py
c6ec6c5a60c3_add_candidate_profile_certificates_.py
ee0b4a5a4219_create_users_table.py
```

## Dependencies

Backend (81): `a l e m b i c = = 1 . 2 0 . 0 `, ` `, ` a n n o t a t e d - d o c = = 0 . 0 . 5 `, ` `, ` a n n o t a t e d - t y p e s = = 0 . 8 . 0 `, ` `, ` a n y i o = = 4 . 1 5 . 1 `, ` `, ` a r g o n 2 - c f f i = = 2 5 . 1 . 0 `, ` `, ` a r g o n 2 - c f f i - b i n d i n g s = = 2 6 . 1 . 0 `, ` `, ` a s y n c p g = = 0 . 3 1 . 0 `, ` `, ` c e r t i f i = = 2 0 2 6 . 7 . 2 2 `, ` `, ` c f f i = = 2 . 1 . 1 `, ` `, ` c l i c k = = 8 . 5 . 0 `, ` `, ` d n s p y t h o n = = 2 . 8 . 0 `, ` `, ` e m a i l - v a l i d a t o r = = 2 . 3 . 0 `, ` `, ` f a s t a p i = = 0 . 1 4 1 . 1 `, ` `, ` g r e e n l e t = = 3 . 5 . 6 `, ` `, ` h 1 1 = = 0 . 1 6 . 0 `, ` `, ` h t t p c o r e = = 1 . 0 . 9 `, ` `, ` h t t p t o o l s = = 0 . 8 . 0 `, ` `, ` h t t p x = = 0 . 2 8 . 1 `, ` `, ` i d n a = = 3 . 2 0 `, ` `, ` M a k o = = 1 . 4 . 3 `, ` `, ` M a r k u p S a f e = = 3 . 0 . 3 `, ` `, ` p g v e c t o r = = 0 . 5 . 0 `, ` `, ` p w d l i b = = 0 . 3 . 1 `, ` `, ` p y c p a r s e r = = 3 . 0 `, ` `, ` p y d a n t i c = = 2 . 1 3 . 5 `, ` `, ` p y d a n t i c - s e t t i n g s = = 2 . 1 5 . 0 `, ` `, ` p y d a n t i c _ c o r e = = 2 . 4 6 . 5 `, ` `, ` P y J W T = = 2 . 1 5 . 0 `, ` `, ` p y m u p d f = = 1 . 2 8 . 2 `, ` `, ` p y t h o n - d o t e n v = = 1 . 2 . 3 `, ` `, ` p y t h o n - m u l t i p a r t = = 0 . 0 . 3 2 `, ` `, ` P y Y A M L = = 6 . 0 . 3 `, ` `, ` S Q L A l c h e m y = = 2 . 0 . 5 4 `, ` `, ` s t a r l e t t e = = 1 . 7 . 0 `, ` `, ` t y p i n g - i n s p e c t i o n = = 0 . 4 . 4 `, ` `, ` t y p i n g _ e x t e n s i o n s = = 4 . 1 6 . 0 `, ` `, ` u v i c o r n = = 0 . 5 3 . 0 `, ` `, ` w a t c h f i l e s = = 1 . 3 . 0 `, ` `, ` w e b s o c k e t s = = 1 7 . 1 `, ` `, ` f a s t e m b e d `, ` `, ` `

Frontend runtime (11): `@react-three/drei`, `@react-three/fiber`, `axios`, `clsx`, `framer-motion`, `lucide-react`, `react`, `react-dom`, `react-router-dom`, `three`, `zustand`

Frontend dev (14): `@eslint/js`, `@tailwindcss/vite`, `@types/node`, `@types/react`, `@types/react-dom`, `@vitejs/plugin-react`, `eslint`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`, `globals`, `tailwindcss`, `typescript`, `typescript-eslint`, `vite`
