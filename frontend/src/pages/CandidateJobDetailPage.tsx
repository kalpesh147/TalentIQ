import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, MapPin } from "lucide-react";
import { applyToJob, fetchJobDetail, type CandidateJob } from "../api/candidateJobs";
import { matchTone } from "../components/matchTone";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function errorMessage(err: any, fallback: string): string {
  const detail = err?.response?.data?.detail;
  return typeof detail === "string" ? detail : fallback;
}

function Chips({ items, cls }: { items: string[]; cls: string }) {
  if (items.length === 0) return <span className="text-xs text-[var(--color-text-faint)]">None</span>;
  return (
    <>
      {items.map((s) => (
        <span key={s} className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${cls}`}>
          {s}
        </span>
      ))}
    </>
  );
}

export default function CandidateJobDetailPage() {
  const { id } = useParams();
  const [job, setJob] = useState<CandidateJob | null>(null);
  const [error, setError] = useState("");
  const [applying, setApplying] = useState(false);

  useEffect(() => {
    if (!id) return;
    fetchJobDetail(id)
      .then(setJob)
      .catch((e) => setError(errorMessage(e, "Could not load this job.")));
  }, [id]);

  async function handleApply() {
    if (!id) return;
    setApplying(true);
    setError("");
    try {
      const r = await applyToJob(id);
      setJob((j) => (j ? { ...j, applied: true, stage: r.stage } : j));
    } catch (e) {
      setError(errorMessage(e, "Could not apply."));
    } finally {
      setApplying(false);
    }
  }

  if (!job) {
    return (
      <div className="mx-auto max-w-3xl">
        <Link to="/my-jobs" className="inline-flex items-center gap-1 text-sm text-[var(--color-text-muted)]">
          <ArrowLeft size={14} /> All jobs
        </Link>
        <p className={`mt-6 text-sm ${error ? "text-[var(--color-danger)]" : "text-[var(--color-text-muted)]"}`}>
          {error || "Loading…"}
        </p>
      </div>
    );
  }

  const gap = job.missing_required;

  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/my-jobs" className="inline-flex items-center gap-1 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)]">
        <ArrowLeft size={14} /> All jobs
      </Link>

      <div className="glass-panel mt-3 flex items-start justify-between gap-5 rounded-[var(--radius-xl)] p-6">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold text-[var(--color-text)]">{job.title}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-[var(--color-text-muted)]">
            {job.location && (
              <span className="flex items-center gap-1">
                <MapPin size={12} /> {job.location}
              </span>
            )}
            {job.experience_level && <span className="capitalize">{job.experience_level}</span>}
          </div>
        </div>
        <div className={`flex h-20 w-20 shrink-0 flex-col items-center justify-center rounded-[var(--radius-lg)] border ${matchTone(job.match_percent)}`}>
          <span className="text-2xl font-bold leading-none">{Math.round(job.match_percent)}%</span>
          <span className="mt-1 text-[10px] leading-none opacity-80">your match</span>
        </div>
      </div>

      <div className="glass-panel mt-4 space-y-4 rounded-[var(--radius-xl)] p-6">
        <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">Skill gap</p>
        <div>
          <p className="mb-2 text-xs text-[var(--color-text-muted)]">Required you have</p>
          <div className="flex flex-wrap gap-1.5">
            <Chips
              items={job.matched_required.filter((s) => !job.implied_required.includes(s))}
              cls="bg-[var(--color-success)]/15 text-[var(--color-success)]"
            />
            <Chips
              items={job.implied_required}
              cls="border border-dashed border-[var(--color-success)]/50 text-[var(--color-success)]"
            />
          </div>
          {job.implied_required.length > 0 && (
            <p className="mt-2 text-[11px] text-[var(--color-text-faint)]">
              Dashed = implied by related skills on your profile.
            </p>
          )}
        </div>
        <div>
          <p className="mb-2 text-xs text-[var(--color-text-muted)]">Required you're missing</p>
          <div className="flex flex-wrap gap-1.5">
            <Chips items={gap} cls="bg-[var(--color-danger)]/10 text-[var(--color-danger)]" />
          </div>
        </div>
        {(job.matched_nice.length > 0 || job.missing_nice.length > 0) && (
          <div>
            <p className="mb-2 text-xs text-[var(--color-text-muted)]">Nice to have</p>
            <div className="flex flex-wrap gap-1.5">
              <Chips items={job.matched_nice} cls="bg-white/5 text-[var(--color-success)]" />
              <Chips items={job.missing_nice} cls="bg-white/5 text-[var(--color-text-muted)]" />
            </div>
          </div>
        )}
        {job.capped_no_required_match && (
          <p className="text-xs text-[var(--color-warning)]">
            None of the required skills match your profile, so the score is capped.
          </p>
        )}
      </div>

      <div className="glass-panel mt-4 rounded-[var(--radius-xl)] p-6">
        <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">About the role</p>
        <p className="mt-3 whitespace-pre-line text-sm text-[var(--color-text)]">{job.description}</p>
      </div>

      <div className="mt-5 flex items-center gap-4">
        {job.applied ? (
          <span className="rounded-[var(--radius-md)] bg-[var(--color-success)]/15 px-5 py-2 text-sm font-medium capitalize text-[var(--color-success)]">
            {job.stage === "applied" ? "Applied" : `Applied · ${job.stage}`}
          </span>
        ) : (
          <button
            onClick={handleApply}
            disabled={applying}
            className="rounded-[var(--radius-md)] bg-[var(--color-brand-500)] px-6 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-600)] disabled:opacity-50"
          >
            {applying ? "Applying…" : "Apply"}
          </button>
        )}
        <Link to="/my-applications" className="text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)]">
          My applications
        </Link>
      </div>
      {error && <p className="mt-3 text-sm text-[var(--color-danger)]">{error}</p>}
    </div>
  );
}