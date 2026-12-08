import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { fetchOverview, type Overview } from "../api/analytics";

function Panel({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <section className="glass-panel rounded-[var(--radius-xl)] p-6">
      <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">{title}</p>
      {note && <p className="mt-1 text-[11px] text-[var(--color-text-faint)]">{note}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

function Kpi({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="glass-panel rounded-[var(--radius-xl)] p-5">
      <p className="text-xs text-[var(--color-text-muted)]">{label}</p>
      <p className="mt-2 text-2xl font-bold text-[var(--color-text)]">{value}</p>
      {hint && <p className="mt-1 text-[11px] text-[var(--color-text-faint)]">{hint}</p>}
    </div>
  );
}

function Bar({ pct, tone = "brand" }: { pct: number; tone?: "brand" | "accent" | "warning" }) {
  const color = {
    brand: "bg-[var(--color-brand-500)]",
    accent: "bg-[var(--color-accent-500)]",
    warning: "bg-[var(--color-warning)]",
  }[tone];
  return (
    <div className="h-2 w-full rounded-full bg-white/5">
      <div className={`h-2 rounded-full ${color}`} style={{ width: `${Math.max(0, Math.min(100, pct))}%` }} />
    </div>
  );
}

const STAGE_LABEL: Record<string, string> = {
  applied: "Applied",
  shortlisted: "Shortlisted or later",
  interview: "Interview or later",
  offer: "Offer",
};

export default function AnalyticsPage() {
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchOverview()
      .then(setData)
      .catch(() => setError("Could not load analytics."));
  }, []);

  if (error) return <p className="text-sm text-[var(--color-danger)]">{error}</p>;
  if (!data) return <p className="text-sm text-[var(--color-text-muted)]">Crunching the numbers…</p>;

  const { kpis, funnel, per_job, skills, score_distribution, applications_per_day } = data;
  const maxDay = Math.max(1, ...applications_per_day.map((d) => d.count));
  const maxBand = Math.max(1, ...score_distribution.map((b) => b.count));
  const maxDemand = Math.max(1, ...skills.items.map((s) => s.demand_jobs));

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-[var(--color-text)]">Hiring analytics</h1>
        <p className="mt-1 text-sm text-[var(--color-text-muted)]">
          Computed from your jobs, applications and the candidate pool. No AI model is involved in these numbers.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Kpi label="Open jobs" value={String(kpis.open_jobs)} hint={`${kpis.total_jobs} in total`} />
        <Kpi label="Applications" value={String(kpis.applications)} />
        <Kpi label="Candidates in pool" value={String(kpis.candidates_in_pool)} />
        <Kpi
          label="Avg applicant match"
          value={kpis.avg_applicant_match === null ? "–" : `${kpis.avg_applicant_match}%`}
          hint={kpis.applications ? `${kpis.shortlist_rate_pct}% shortlisted or further` : "No applications yet"}
        />
      </div>

      <Panel
        title="Hiring funnel"
        note="Each stage counts applications currently at that stage or beyond. Rejections are listed separately because the stage a candidate was rejected at is not recorded."
      >
        {funnel.total === 0 ? (
          <p className="text-sm text-[var(--color-text-muted)]">No applications yet.</p>
        ) : (
          <div className="space-y-4">
            {funnel.steps.map((s) => (
              <div key={s.stage}>
                <div className="mb-1 flex items-baseline justify-between text-sm">
                  <span className="text-[var(--color-text)]">{STAGE_LABEL[s.stage]}</span>
                  <span className="text-[var(--color-text-muted)]">
                    {s.count}
                    {s.pct_of_previous !== null && (
                      <span className="ml-2 text-[11px] text-[var(--color-text-faint)]">
                        {s.pct_of_previous}% of previous stage
                      </span>
                    )}
                  </span>
                </div>
                <Bar pct={s.pct_of_applied} />
              </div>
            ))}
            <p className="text-xs text-[var(--color-text-muted)]">Rejected: {funnel.rejected}</p>
          </div>
        )}
      </Panel>

      <div className="grid gap-5 md:grid-cols-2">
        <Panel title={`Applications, last ${data.days} days`}>
          <div className="flex h-32 items-end gap-[3px]" role="img" aria-label="Applications per day">
            {applications_per_day.map((d) => (
              <div
                key={d.date}
                title={`${d.date}: ${d.count}`}
                className="flex-1 rounded-t bg-[var(--color-brand-500)]/80"
                style={{ height: `${d.count === 0 ? 2 : (d.count / maxDay) * 100}%`, opacity: d.count === 0 ? 0.25 : 1 }}
              />
            ))}
          </div>
          <div className="mt-2 flex justify-between text-[11px] text-[var(--color-text-faint)]">
            <span>{applications_per_day[0]?.date}</span>
            <span>{applications_per_day[applications_per_day.length - 1]?.date}</span>
          </div>
        </Panel>

        <Panel title="Talent Score of the candidate pool" note="How many candidates fall in each band.">
          <div className="space-y-3">
            {score_distribution.map((b) => (
              <div key={b.band}>
                <div className="mb-1 flex justify-between text-xs">
                  <span className="text-[var(--color-text)]">{b.band}</span>
                  <span className="text-[var(--color-text-muted)]">
                    {b.count} · {b.pct}%
                  </span>
                </div>
                <Bar pct={(b.count / maxBand) * 100} tone="accent" />
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <Panel
        title="Skills: demand against supply"
        note={`Demand is the number of open jobs requiring a skill. Supply is the share of the ${skills.total_candidates} candidates who list it. A skill is flagged scarce when under ${skills.scarce_below_pct}% of candidates have it.`}
      >
        {skills.items.length === 0 ? (
          <p className="text-sm text-[var(--color-text-muted)]">No open jobs with required skills.</p>
        ) : (
          <div className="space-y-4">
            {skills.items.map((s) => (
              <div key={s.skill} className="grid grid-cols-[8rem_1fr_1fr_5rem] items-center gap-4 text-xs">
                <span className="truncate text-sm text-[var(--color-text)]">{s.skill}</span>
                <div>
                  <p className="mb-1 text-[var(--color-text-muted)]">{s.demand_jobs} open job{s.demand_jobs === 1 ? "" : "s"}</p>
                  <Bar pct={(s.demand_jobs / maxDemand) * 100} />
                </div>
                <div>
                  <p className="mb-1 text-[var(--color-text-muted)]">
                    {s.supply_candidates} candidate{s.supply_candidates === 1 ? "" : "s"} ({s.supply_pct}%)
                  </p>
                  <Bar pct={s.supply_pct} tone={s.scarce ? "warning" : "accent"} />
                </div>
                <span className={s.scarce ? "text-[var(--color-warning)]" : "text-[var(--color-text-faint)]"}>
                  {s.scarce ? "Scarce" : "Covered"}
                </span>
              </div>
            ))}
          </div>
        )}
      </Panel>

      <Panel title="Jobs">
        {per_job.length === 0 ? (
          <p className="text-sm text-[var(--color-text-muted)]">No jobs yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-[var(--color-text-muted)]">
                <tr>
                  <th className="pb-2 font-medium">Job</th>
                  <th className="pb-2 font-medium">Status</th>
                  <th className="pb-2 text-right font-medium">Applied</th>
                  <th className="pb-2 text-right font-medium">Shortlisted+</th>
                  <th className="pb-2 text-right font-medium">Offers</th>
                  <th className="pb-2 text-right font-medium">Rejected</th>
                  <th className="pb-2 text-right font-medium">Avg match</th>
                </tr>
              </thead>
              <tbody>
                {per_job.map((j) => (
                  <tr key={j.job_id} className="border-t border-[var(--color-border)] text-[var(--color-text)]">
                    <td className="py-2">
                      <Link to={`/jobs/${j.job_id}`} className="hover:underline">
                        {j.title}
                      </Link>
                    </td>
                    <td className="py-2 capitalize text-[var(--color-text-muted)]">{j.status}</td>
                    <td className="py-2 text-right">{j.applications}</td>
                    <td className="py-2 text-right">{j.shortlisted_or_beyond}</td>
                    <td className="py-2 text-right">{j.offers}</td>
                    <td className="py-2 text-right">{j.rejected}</td>
                    <td className="py-2 text-right">{j.avg_match === null ? "–" : `${j.avg_match}%`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}