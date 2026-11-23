import { motion } from "framer-motion";
import { useAuthStore } from "../store/authStore";
import type { TalentScore } from "../types/score";

const LABELS: Record<string, string> = {
  coding_ability: "Coding ability",
  project_quality: "Project quality",
  leadership: "Leadership",
  problem_solving: "Problem solving",
  innovation: "Innovation",
  community: "Community",
  technical_consistency: "Technical consistency",
};

const SOURCE_LABELS: Record<string, string> = {
  resume: "resume",
  github: "GitHub",
  certificates: "certificates",
  hackathons: "hackathons",
  linkedin: "LinkedIn",
};

function Gauge({ value }: { value: number }) {
  const size = 148;
  const stroke = 10;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (value / 100) * circumference;

  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id="score-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#6366f1" />
            <stop offset="100%" stopColor="#22d3ee" />
          </linearGradient>
        </defs>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(255,255,255,0.08)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="url(#score-gradient)"
          strokeWidth={stroke}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 1.2s ease-out" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-bold text-[var(--color-text)]">{value}</span>
        <span className="text-xs text-[var(--color-text-muted)]">out of 100</span>
      </div>
    </div>
  );
}

export default function ScoreCard({ score }: { score: TalentScore }) {
  const isCandidate = useAuthStore((s) => s.user?.role === "candidate");

  const missing = Object.entries(score.data_sources)
    .filter(([, present]) => !present)
    .map(([key]) => SOURCE_LABELS[key] ?? key);

  return (
    <div className="glass-panel rounded-[var(--radius-xl)] p-6">
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
          AI Talent Score
        </p>
        <span className="rounded-full bg-[var(--color-brand-500)]/15 px-3 py-1 text-xs font-medium text-[var(--color-brand-400)]">
          {score.label}
        </span>
      </div>

      <div className="mt-5 flex flex-col items-center gap-8 md:flex-row md:items-start">
        <Gauge value={score.overall} />

        <div className="w-full flex-1 space-y-3">
          {Object.entries(score.dimensions).map(([key, dim], i) => (
            <div key={key} title={dim.evidence.join("\n")} className="cursor-help">
              <div className="flex items-center justify-between text-xs">
                <span className="text-[var(--color-text)]">
                  {LABELS[key] ?? key}
                  {dim.confidence === "low" && (
                    <span className="ml-2 text-[var(--color-text-faint)]">
                      low confidence
                    </span>
                  )}
                </span>
                <span className="font-medium text-[var(--color-text)]">{dim.score}</span>
              </div>
              <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${dim.score}%` }}
                  transition={{ duration: 0.8, delay: 0.1 + i * 0.07, ease: "easeOut" }}
                  className="h-full rounded-full bg-gradient-to-r from-[var(--color-brand-500)] to-[var(--color-accent-500)]"
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      <p className="mt-5 text-xs text-[var(--color-text-faint)]">
        Based on {Object.values(score.data_sources).filter(Boolean).length} of{" "}
        {Object.keys(score.data_sources).length} data sources
        {missing.length > 0 &&
          (isCandidate ? (
            <> · add {missing.join(", ")} to improve accuracy</>
          ) : (
            <> · not provided: {missing.join(", ")}</>
          ))}
        . Hover a bar to see the evidence behind it.
      </p>
    </div>
  );
}