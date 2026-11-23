export interface ScoreDimension {
  score: number;
  evidence: string[];
  confidence: "low" | "medium" | "high";
}

export interface TalentScore {
  overall: number;
  label: string;
  dimensions: Record<string, ScoreDimension>;
  weights: Record<string, number>;
  data_sources: Record<string, boolean>;
  data_completeness: number;
}