import { apiClient } from "../lib/apiClient";
import type { ApplicationStage, ExperienceLevel } from "./jobs";

export interface CandidateJob {
  id: string;
  title: string;
  description: string;
  required_skills: string[];
  nice_to_have_skills: string[];
  experience_level: ExperienceLevel | null;
  location: string | null;
  status: string;
  created_at: string;
  match_percent: number;
  matched_required: string[];
  missing_required: string[];
  implied_required: string[];
  matched_nice: string[];
  missing_nice: string[];
  capped_no_required_match: boolean;
  applied: boolean;
  stage: ApplicationStage | null;
}

export interface MyApplication {
  application_id: string;
  stage: ApplicationStage;
  applied_at: string;
  job_id: string;
  title: string;
  location: string | null;
  job_status: string;
  required_skills: string[];
}

export async function browseJobs() {
  const { data } = await apiClient.get<{ total: number; items: CandidateJob[] }>("/api/candidate/jobs");
  return data;
}

export async function fetchJobDetail(id: string) {
  const { data } = await apiClient.get<CandidateJob>(`/api/candidate/jobs/${id}`);
  return data;
}

export async function applyToJob(id: string) {
  const { data } = await apiClient.post<{ application_id: string; stage: ApplicationStage }>(
    `/api/candidate/jobs/${id}/apply`
  );
  return data;
}

export async function fetchMyApplications() {
  const { data } = await apiClient.get<{ total: number; items: MyApplication[] }>(
    "/api/candidate/jobs/applications/mine"
  );
  return data;
}