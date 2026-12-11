import { apiClient } from "../lib/apiClient";

export interface SkillStatus {
  skill: string;
  best_score: number | null;
  verified: boolean;
}

export interface Overview {
  skills: SkillStatus[];
  verified_at: number;
  coding_best: number | null;
  coding_attempts: number;
  limits: { quiz_per_skill_per_day: number; coding_per_day: number };
}

export interface QuizQuestion {
  question: string;
  options: string[];
  level: "basic" | "intermediate" | "advanced";
}

export interface Quiz {
  id: string;
  skill: string;
  minutes: number;
  questions: QuizQuestion[];
}

export interface QuizReview {
  question: string;
  options: string[];
  chosen: number | null;
  correct_index: number;
  correct: boolean;
  explanation: string;
  level: string;
}

export interface QuizResult {
  skill: string;
  score: number;
  correct: number;
  total: number;
  verified: boolean;
  detail: QuizReview[];
}

export interface VisibleTest {
  args: unknown[];
  expected: unknown;
  ok: boolean;
  got: string | null;
  error: string | null;
}

export interface CodingProblem {
  id: string;
  title: string;
  difficulty: "easy" | "medium";
  statement: string;
  function: string;
  starter: string;
  visible_tests: { args: unknown[]; expected: unknown }[];
  hidden_test_count: number;
}

export interface CodingAttempt {
  id: string;
  minutes: number;
  problems: CodingProblem[];
}

export interface RunResult {
  tests: VisibleTest[];
  timed_out: boolean;
  error: string | null;
}

export interface ProblemResult {
  id: string;
  title: string;
  passed: number;
  total: number;
  score: number;
  visible: VisibleTest[];
  hidden_passed: number;
  hidden_total: number;
  timed_out: boolean;
  error: string | null;
}

export interface CodingResult {
  score: number;
  problems: ProblemResult[];
}

export interface Verification {
  verified_skills?: { skill: string; score: number }[];
  coding_best?: number | null;
  quiz_attempts?: number;
  coding_attempts?: number;
}

export const fetchOverview = () =>
  apiClient.get<Overview>("/api/assessments/overview").then((r) => r.data);

export const startQuiz = (skill: string) =>
  apiClient.post<Quiz>("/api/assessments/quiz", { skill }).then((r) => r.data);

export const submitQuiz = (id: string, answers: (number | null)[]) =>
  apiClient.post<QuizResult>(`/api/assessments/quiz/${id}/submit`, { answers }).then((r) => r.data);

export const startCoding = () =>
  apiClient.post<CodingAttempt>("/api/assessments/coding").then((r) => r.data);

export const runCoding = (id: string, problem_id: string, code: string) =>
  apiClient
    .post<RunResult>(`/api/assessments/coding/${id}/run`, { problem_id, code })
    .then((r) => r.data);

export const submitCoding = (id: string, solutions: Record<string, string>) =>
  apiClient
    .post<CodingResult>(`/api/assessments/coding/${id}/submit`, { solutions })
    .then((r) => r.data);

export function apiError(err: unknown, fallback: string): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  return typeof detail === "string" ? detail : fallback;
}