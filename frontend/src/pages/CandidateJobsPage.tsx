import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MapPin } from "lucide-react";
import { browseJobs, type CandidateJob } from "../api/candidateJobs";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function errorMessage(err: any, fallback: string): string {
  const detail = err?.response?.data?.detail;
  return typeof detail === "string" ? detail : fallback;
}

export function matchTone(p: number): string {
  if (p >= 70) return "text-[var(--color-success)] bg-[var(--color-success)]/10 border-[var(--color-success)]/30";
  if (p >= 45) return "text-[var(--color-brand-400)] bg-[var(--color-brand-500)]/10 border-[var(--color-brand-500)]/30";
  return "text-[var(--color-warning)] bg-[var(--color-warning)]/10 border-[var(--color-warning)]/30";
}

export default function CandidateJobsPage() {
  const [jobs, setJobs] = useState<CandidateJob[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    browseJobs()
      .then((r) => setJobs(r.items))
      .catch((e) => setError(errorMessage(e, "Could not load jobs.")))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-4xl">
      <h1 className="text-2xl font-bold text-[var(--color-text)]">Job matches</h1>
      <p className="mt-1 text-sm text-[var(--color-text-muted)]">
        Open roles ranked by how well your profile fits.
      </p>

      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}
      {loading && <p className="mt-6 text-sm text-[var(--color-text-muted)]">Matching you to jobs…</p>}
      {!loading && !error && jobs.length === 0 && (
        <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-8 text-center text-sm text-[var(--color-text-muted)]">
          No open jobs right now.
        </div>
      )}

      <div className="mt-4 space-y-3">
        {jobs.map((j) => (
          <Link
            key={j.id}
            to={`/my-jobs/${j.id}`}
            className="glass-panel flex items-start gap-5 rounded-[var(--radius-xl)] p-5 transition-colors hover:border-[var(--color-border-strong)]"
          >
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-[var(--color-text)]">{j.title}</p>
              <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-[var(--color-text-muted)]">
                {j.location && (
                  <span className="flex items-center gap-1">
                    <MapPin size={12} /> {j.location}
                  </span>
                )}
                {j.experience_level && <span className="capitalize">{j.experience_level}</span>}
                {j.applied && (
                  <span className="rounded-full bg-[var(--color-success)]/15 px-2 py-0.5 text-[11px] font-medium capitalize text-[var(--color-success)]">
                    {j.stage}
                  </span>
                )}
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {j.matched_required.map((s) => (
                  <span key={s} className="rounded-full bg-[var(--color-success)]/15 px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-success)]">
                    {s}
                  </span>
                ))}
                {j.missing_required.map((s) => (
                  <span key={s} className="rounded-full bg-[var(--color-danger)]/10 px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-danger)] line-through decoration-1">
                    {s}
                  </span>
                ))}
              </div>
            </div>
            <div className={`flex h-16 w-16 shrink-0 flex-col items-center justify-center rounded-[var(--radius-lg)] border ${matchTone(j.match_percent)}`}>
              <span className="text-xl font-bold leading-none">{Math.round(j.match_percent)}%</span>
              <span className="mt-1 text-[10px] leading-none opacity-80">match</span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}