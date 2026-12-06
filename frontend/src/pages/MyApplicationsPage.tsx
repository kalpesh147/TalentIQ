import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchMyApplications, type MyApplication } from "../api/candidateJobs";
import type { ApplicationStage } from "../api/jobs";

const STAGES: ApplicationStage[] = ["applied", "shortlisted", "interview", "offer"];

function Progress({ stage }: { stage: ApplicationStage }) {
  if (stage === "rejected") {
    return <span className="rounded-full bg-[var(--color-danger)]/10 px-2.5 py-1 text-[11px] font-medium text-[var(--color-danger)]">Not selected</span>;
  }
  const current = STAGES.indexOf(stage);
  return (
    <div className="flex items-center gap-1.5">
      {STAGES.map((s, i) => (
        <div key={s} className="flex items-center gap-1.5">
          <span
            className={`rounded-full px-2.5 py-1 text-[11px] font-medium capitalize ${
              i <= current
                ? "bg-[var(--color-brand-500)]/20 text-[var(--color-brand-400)]"
                : "bg-white/5 text-[var(--color-text-faint)]"
            }`}
          >
            {s}
          </span>
        </div>
      ))}
    </div>
  );
}

export default function MyApplicationsPage() {
  const [items, setItems] = useState<MyApplication[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchMyApplications()
      .then((r) => setItems(r.items))
      .catch(() => setError("Could not load your applications."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-4xl">
      <h1 className="text-2xl font-bold text-[var(--color-text)]">My applications</h1>
      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}
      {loading && <p className="mt-6 text-sm text-[var(--color-text-muted)]">Loading…</p>}
      {!loading && !error && items.length === 0 && (
        <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-8 text-center text-sm text-[var(--color-text-muted)]">
          You haven't applied anywhere yet.{" "}
          <Link to="/my-jobs" className="text-[var(--color-brand-400)] underline">
            Browse jobs
          </Link>
        </div>
      )}
      <div className="mt-4 space-y-3">
        {items.map((a) => (
          <Link
            key={a.application_id}
            to={`/my-jobs/${a.job_id}`}
            className="glass-panel block rounded-[var(--radius-xl)] p-5 transition-colors hover:border-[var(--color-border-strong)]"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-[var(--color-text)]">{a.title}</p>
                <p className="mt-1 text-xs text-[var(--color-text-muted)]">
                  Applied {new Date(a.applied_at).toLocaleDateString()}
                  {a.location ? ` · ${a.location}` : ""}
                  {a.job_status === "closed" ? " · Role closed" : ""}
                </p>
              </div>
              <Progress stage={a.stage} />
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}