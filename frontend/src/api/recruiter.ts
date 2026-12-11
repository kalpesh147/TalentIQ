import { apiClient } from "../lib/apiClient";
import type { Certificate, Hackathon } from "../types/profile";
import type { TalentScore } from "../types/score";
import type { Verification } from "./assessments";

export interface CandidateSummary {
  user_id: string;
  full_name: string;
  headline: string | null;
  location: string | null;
  overall: number;
  label: string;
  top_skills: string[];
  skill_count: number;
  github_repos: number;
  github_stars: number;
  hackathon_count: number;
  certificate_count: number;
  data_completeness: number;
  verified_skills?: string[];
  matched_skills?: string[];
}

export interface CandidateList {
  total: number;
  items: CandidateSummary[];
}

export interface CandidateDetail {
  user: { id: string; full_name: string; email: string };
  profile: {
    headline: string | null;
    bio: string | null;
    location: string | null;
    portfolio_url: string | null;
    skills: string[];
    github_username: string | null;
    github_stats: Record<string, unknown>;
    github_synced_at: string | null;
    certificates: Certificate[];
    hackathons: Hackathon[];
  };
  score: TalentScore;
  verification?: Verification;
}

export interface CopilotFilters {
  skills_all: string[];
  skills_any: string[];
  location: string | null;
  min_score: number;
  min_hackathons: number;
  keywords: string[];
}

export interface CopilotResult {
  query: string;
  parsed_by: "llm" | "keyword";
  filters: CopilotFilters;
  has_filters: boolean;
  total: number;
  items: CandidateSummary[];
}

export async function fetchCandidates(params: {
  q?: string;
  minScore?: number;
  sort?: "score" | "name";
}): Promise<CandidateList> {
  const { data } = await apiClient.get<CandidateList>("/api/recruiter/candidates", {
    params: {
      q: params.q || undefined,
      min_score: params.minScore || undefined,
      sort: params.sort,
    },
  });
  return data;
}

export async function fetchCandidate(userId: string): Promise<CandidateDetail> {
  const { data } = await apiClient.get<CandidateDetail>(`/api/recruiter/candidates/${userId}`);
  return data;
}

export async function copilotSearch(query: string): Promise<CopilotResult> {
  const { data } = await apiClient.post<CopilotResult>("/api/recruiter/copilot", { query });
  return data;
}