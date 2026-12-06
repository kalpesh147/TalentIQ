import { apiClient } from "../lib/apiClient";

export type ExperienceLevel = "intern" | "entry" | "mid" | "senior";
export type ApplicationStage = "applied" | "shortlisted" | "interview" | "offer" | "rejected";

export interface Job {
  id: string;
  recruiter_id: string;
  title: string;
  description: string;
  required_skills: string[];
  nice_to_have_skills: string[];
  experience_level: ExperienceLevel | null;
  location: string | null;
  status: "open" | "closed";
  created_at: string;
  updated_at: string;
}

export interface JobListItem extends Job {
  application_count: number;
}

export interface JobWriteResult extends Job {
  unrecognized_skills: string[];
}

export interface JobInput {
  title: string;
  description: string;
  required_skills: string[];
  nice_to_have_skills: string[];
  experience_level: ExperienceLevel | null;
  location: string | null;
}

export interface MatchRow {
  user_id: string;
  full_name: string;
  headline: string | null;
  location: string | null;
  match_percent: number;
  matched_required: string[];
  missing_required: string[];
  implied_required: string[];
  matched_nice: string[];
  missing_nice: string[];
  semantic_cosine: number | null;
  talent_label: string;
  capped_no_required_match: boolean;
  applied: boolean;
  application_id: string | null;
  stage: ApplicationStage | null;
}

export interface MatchResult {
  job: Job;
  total: number;
  items: MatchRow[];
}

export async function fetchJobs(status?: "open" | "closed") {
  const { data } = await apiClient.get<{ total: number; items: JobListItem[] }>(
    "/api/recruiter/jobs",
    { params: { status } }
  );
  return data;
}

export async function fetchJob(id: string) {
  const { data } = await apiClient.get<Job>(`/api/recruiter/jobs/${id}`);
  return data;
}

export async function createJob(body: JobInput) {
  const { data } = await apiClient.post<JobWriteResult>("/api/recruiter/jobs", body);
  return data;
}

export async function updateJob(id: string, body: Partial<JobInput> & { status?: "open" | "closed" }) {
  const { data } = await apiClient.patch<JobWriteResult>(`/api/recruiter/jobs/${id}`, body);
  return data;
}

export async function fetchMatches(
  id: string,
  params: { appliedOnly?: boolean; minMatch?: number } = {}
) {
  const { data } = await apiClient.get<MatchResult>(`/api/recruiter/jobs/${id}/matches`, {
    params: { applied_only: params.appliedOnly || undefined, min_match: params.minMatch || undefined },
  });
  return data;
}

export async function setApplicationStage(jobId: string, applicationId: string, stage: ApplicationStage) {
  const { data } = await apiClient.patch<{ id: string; stage: ApplicationStage }>(
    `/api/recruiter/jobs/${jobId}/applications/${applicationId}`,
    { stage }
  );
  return data;
}