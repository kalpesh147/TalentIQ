import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, MapPin, Pencil } from "lucide-react";
import {
  fetchMatches,
  setApplicationStage,
  type ApplicationStage,
  type MatchResult,
  type MatchRow,
} from "../api/jobs";

const STAGES: ApplicationStage[] = ["applied", "shortlisted", "interview", "offer", "rejected"];

function matchTone(p: number): string {
  if (p >= 70) return "text-[var(--color-success)] bg-[var(--color-success)]/10 border-[var(--color-success)]/30";
  if (p >= 45) return "text-[var(--color-brand-400)] bg-[var(--color-brand-500)]/10 border-[var(--color-brand-500)]/30";
  return "text-[var(--color-warning)] bg-[var(--color-warning)]/10 border-[var(--color-warning)]/30";
}

function SkillChips({ items, kind }: { items: string[]; kind: "have" | "implied" | "missing" | "nice" }) {
  const cls = {
    have: "bg-[var(--color-success)]/15 text-[var(--color-success)]",
    implied: "border border-dashed border-[var(--color-success)]/50 text-[var(--color-success)]",
    missing: "bg-[var(--color-danger)]/10 text-[var(--color-danger)] line-through decoration-1",
    nice: "bg-white/5 text-[var(--color-text-muted)]",
  }[kind];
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

function Row({ m, jobId, onStage }: { m: MatchRow; jobId: string; onStage: (m: MatchRow, s: ApplicationStage) => void }) {
  return (
    <div className="glass-panel rounded-[var(--radius-xl)] p-5">
      <div className="flex items-start gap-5">
        <div className="min-w-0 flex-1">
          <Link to={`/candidates/${m.user_id}`} className="text-sm font-semibold text-[var(--color-text)] hover:underline">
            {m.full_name}
          </Link>
          <p className="truncate text-xs text-[var(--color-text-muted)]">{m.headline || "No headline yet"}</p>
          {m.location && (
            <p className="mt-1 flex items-center gap-1 text-xs text-[var(--color-text-faint)]">
              <MapPin size={12} /> {m.location}
            </p>
          )}
          <div className="mt-3 flex flex-wrap gap-1.5">
            <SkillChips items={m.matched_required.filter((x) => !m.implied_required.includes(x))} kind="have" />
            <SkillChips items={m.implied_required} kind="implied" />
            <SkillChips items={m.missing_required} kind="missing" />
            <SkillChips items={m.matched_nice} kind="nice" />
          </div>
          {m.implied_required.length > 0 && (
            <p className="mt-2 text-[11px] text-[var(--color-text-faint)]">
              Dashed = implied by related skills (e.g. PyTorch implies machine learning).
            </p>
          )}
          {m.capped_no_required_match && (
            <p className="mt-2 text-[11px] text-[var(--color-warning)]">
              No required skills matched, so the score is capped.
            </p>
          )}
          {m.applied && m.application_id && (
            <div className="mt-3 flex items-center gap-2">
              <span className="text-[11px] text-[var(--color-text-muted)]">Stage</span>
              <select
                value={m.stage ?? "applied"}
                onChange={(e) => onStage(m, e.target.value as ApplicationStage)}
                className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-2 py-1 text-xs capitalize text-[var(--color-text)] outline-none"
                aria-label={`Stage for ${m.full_name} on ${jobId}`}
              >
                {STAGES.map((s) => (
                  <option key={s} value={s} className="capitalize">
                    {s}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
        <div className={`flex h-16 w-16 shrink-0 flex-col items-center justify-center rounded-[var(--radius-lg)] border ${matchTone(m.match_percent)}`}>
          <span className="text-xl font-bold leading-none">{Math.round(m.match_percent)}%</span>
          <span className="mt-1 text-[10px] leading-none opacity-80">match</span>
        </div>
      </div>
    </div>
  );
}

export default function JobMatchesPage() {
  const { id } = useParams();
  const [data, setData] = useState<MatchResult | null>(null);
  const [appliedOnly, setAppliedOnly] = useState(false);
  const [minMatch, setMinMatch] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    if (!id) return;
    setLoading(true);
    fetchMatches(id, { appliedOnly, minMatch })
      .then((r) => {
        setData(r);
        setError("");
      })
      .catch(() => setError("Could not load matches."))
      .finally(() => setLoading(false));
  }, [id, appliedOnly, minMatch]);

  useEffect(load, [load]);

  async function handleStage(m: MatchRow, stage: ApplicationStage) {
    if (!id || !m.application_id) return;
    try {
      await setApplicationStage(id, m.application_id, stage);
      setData((d) =>
        d ? { ...d, items: d.items.map((x) => (x.user_id === m.user_id ? { ...x, stage } : x)) } : d
      );
    } catch {
      setError("Could not change the stage.");
    }
  }

  const job = data?.job;

  return (
    <div className="mx-auto max-w-4xl">
      <Link to="/jobs" className="inline-flex items-center gap-1 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)]">
        <ArrowLeft size={14} /> All jobs
      </Link>

      {job && (
        <div className="mt-3 flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[var(--color-text)]">{job.title}</h1>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {job.required_skills.map((s) => (
                <span key={s} className="rounded-full bg-[var(--color-brand-500)]/15 px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-brand-400)]">
                  {s}
                </span>
              ))}
              {job.nice_to_have_skills.map((s) => (
                <span key={s} className="rounded-full bg-white/5 px-2.5 py-0.5 text-[11px] text-[var(--color-text-muted)]">
                  {s}
                </span>
              ))}
            </div>
          </div>
          <Link
            to={`/jobs/${job.id}/edit`}
            className="flex items-center gap-1 rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-1.5 text-sm text-[var(--color-text-muted)] hover:bg-white/5"
          >
            <Pencil size={14} /> Edit
          </Link>
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center gap-4 text-sm text-[var(--color-text-muted)]">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={appliedOnly} onChange={(e) => setAppliedOnly(e.target.checked)} />
          Applicants only
        </label>
        <label className="flex items-center gap-2">
          Min match
          <select
            value={minMatch}
            onChange={(e) => setMinMatch(Number(e.target.value))}
            className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-2 py-1 text-xs text-[var(--color-text)] outline-none"
          >
            {[0, 30, 50, 70].map((v) => (
              <option key={v} value={v}>
                {v === 0 ? "Any" : `${v}%+`}
              </option>
            ))}
          </select>
        </label>
        {data && <span className="text-xs">{data.total} candidates</span>}
      </div>

      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}
      {loading && <p className="mt-6 text-sm text-[var(--color-text-muted)]">Ranking candidates… the first run can take a few seconds while embeddings are built.</p>}

      <div className="mt-4 space-y-3">
        {!loading && data?.items.map((m) => <Row key={m.user_id} m={m} jobId={data.job.id} onStage={handleStage} />)}
        {!loading && data && data.items.length === 0 && (
          <div className="glass-panel rounded-[var(--radius-xl)] p-8 text-center text-sm text-[var(--color-text-muted)]">
            No candidates match these filters.
          </div>
        )}
      </div>
    </div>
  );
}