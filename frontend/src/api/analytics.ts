import { apiClient } from "../lib/apiClient";

export interface FunnelStep {
  stage: string;
  count: number;
  pct_of_applied: number;
  pct_of_previous: number | null;
}

export interface JobStat {
  job_id: string;
  title: string;
  status: "open" | "closed";
  applications: number;
  shortlisted_or_beyond: number;
  offers: number;
  rejected: number;
  avg_match: number | null;
}

export interface SkillRow {
  skill: string;
  demand_jobs: number;
  supply_candidates: number;
  supply_pct: number;
  scarce: boolean;
}

export interface Overview {
  kpis: {
    open_jobs: number;
    total_jobs: number;
    applications: number;
    candidates_in_pool: number;
    avg_applicant_match: number | null;
    shortlist_rate_pct: number;
  };
  funnel: { total: number; rejected: number; steps: FunnelStep[] };
  per_job: JobStat[];
  skills: { total_candidates: number; scarce_below_pct: number; items: SkillRow[] };
  score_distribution: { band: string; count: number; pct: number }[];
  applications_per_day: { date: string; count: number }[];
  days: number;
}

export async function fetchOverview() {
  const { data } = await apiClient.get<Overview>("/api/recruiter/analytics/overview");
  return data;
}