import { apiClient } from "../lib/apiClient";

export type Severity = "high" | "medium" | "low" | "info";
export type Priority = "High" | "Medium" | "Low" | "None";

export interface IntegrityFlag {
  code: string;
  severity: Severity;
  title: string;
  detail: string;
  evidence: string[];
  related: { user_id: string; name: string }[];
}

export interface IntegrityReport {
  priority: Priority;
  points: number;
  flags: IntegrityFlag[];
  skipped: string[];
}

export interface IntegrityListItem {
  user_id: string;
  full_name: string;
  headline: string | null;
  priority: Priority;
  points: number;
  flag_count: number;
  top_flags: string[];
}

export async function fetchIntegrityList() {
  const { data } = await apiClient.get<{ total: number; items: IntegrityListItem[] }>(
    "/api/recruiter/integrity"
  );
  return data;
}

export async function fetchCandidateIntegrity(userId: string) {
  const { data } = await apiClient.get<IntegrityReport>(`/api/recruiter/integrity/${userId}`);
  return data;
}

export async function fetchMyIntegrity() {
  const { data } = await apiClient.get<IntegrityReport>("/api/profile/me/integrity");
  return data;
}