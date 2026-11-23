import { apiClient } from "../lib/apiClient";
import type { TalentScore } from "../types/score";

export async function fetchMyScore(): Promise<TalentScore> {
  const { data } = await apiClient.get<TalentScore>("/api/score/me");
  return data;
}