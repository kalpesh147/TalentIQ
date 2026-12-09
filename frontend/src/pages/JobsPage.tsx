import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, MapPin, Users } from "lucide-react";
import { fetchJobs, type JobListItem } from "../api/jobs";

export default function JobsPage() {
  const [jobs, setJobs] = useState<JobListItem[]>([]);
  const [filter, setFilter] = useState<"all" | "open" | "closed">("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchJobs(filter === "all" ? undefined : filter)
      .then((r) => {
        setJobs(r.items);
        setError("");
      })
      .catch(() => setError("Could not load jobs."))
      .finally(() => setLoading(false));
  }, [filter]);

  return (
    <div className="mx-auto max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Jobs</h1>
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            Post a role and see candidates ranked by how well they fit.
          </p>
        </div>
        <Link
          to="/jobs/new"
          className="flex items-center gap-2 rounded-[var(--radius-md)] bg-[var(--color-brand-500)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-600)]"
        >
          <Plus size={16} /> New job
        </Link>
      </div>

      <div className="mt-6 flex gap-2">
        {(["all", "open", "closed"] as const).map((f) => (
          <button
            key={f}
            onClick={() => { setLoading(true); setFilter(f); }}
            className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${
              filter === f
                ? "bg-[var(--color-brand-500)]/20 text-[var(--color-brand-400)]"
                : "bg-white/5 text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
            }`}
          >
            {f}
          </button>
        ))}
      </div>

      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}
      {loading && <p className="mt-6 text-sm text-[var(--color-text-muted)]">Loading…</p>}
      {!loading && !error && jobs.length === 0 && (
        <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-8 text-center text-sm text-[var(--color-text-muted)]">
          No jobs yet. Create one to see matches.
        </div>
      )}

      <div className="mt-4 space-y-3">
        {jobs.map((j) => (
          <Link
            key={j.id}
            to={`/jobs/${j.id}`}
            className="glass-panel block rounded-[var(--radius-xl)] p-5 transition-colors hover:border-[var(--color-border-strong)]"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-[var(--color-text)]">{j.title}</p>
                <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-[var(--color-text-muted)]">
                  {j.location && (
                    <span className="flex items-center gap-1">
                      <MapPin size={12} /> {j.location}
                    </span>
                  )}
                  {j.experience_level && <span className="capitalize">{j.experience_level}</span>}
                  <span className="flex items-center gap-1">
                    <Users size={12} /> {j.application_count} applied
                  </span>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {j.required_skills.slice(0, 6).map((s) => (
                    <span
                      key={s}
                      className="rounded-full bg-[var(--color-brand-500)]/15 px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-brand-400)]"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <span
                className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-medium capitalize ${
                  j.status === "open"
                    ? "bg-[var(--color-success)]/15 text-[var(--color-success)]"
                    : "bg-white/5 text-[var(--color-text-muted)]"
                }`}
              >
                {j.status}
              </span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}