import { useEffect, useState } from "react";
import { BadgeCheck, Code2, ListChecks } from "lucide-react";
import { fetchOverview, type Overview } from "../api/assessments";
import QuizRunner from "../components/QuizRunner";
import CodingRunner from "../components/CodingRunner";

type Mode = { kind: "home" } | { kind: "quiz"; skill: string } | { kind: "coding" };

export default function VerifyPage() {
  const [mode, setMode] = useState<Mode>({ kind: "home" });
  const [overview, setOverview] = useState<Overview | null>(null);
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let cancelled = false;
    fetchOverview()
      .then((o) => {
        if (!cancelled) setOverview(o);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load your verification status.");
      });
    return () => {
      cancelled = true;
    };
  }, [reload]);

  function backHome() {
    setMode({ kind: "home" });
    setReload((n) => n + 1);
  }

  if (mode.kind === "quiz") return <QuizRunner key={mode.skill} skill={mode.skill} onExit={backHome} />;
  if (mode.kind === "coding") return <CodingRunner onExit={backHome} />;

  return (
    <div className="mx-auto max-w-4xl">
      <h1 className="text-2xl font-bold text-[var(--color-text)]">Skill verification</h1>
      <p className="mt-1 text-sm text-[var(--color-text-muted)]">
        Prove the skills on your profile. Verified skills show a badge to recruiters and raise your
        Talent Score. Your best result is kept, so a bad retake never costs you.
      </p>
      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}
      {!overview && !error && <p className="mt-6 text-sm text-[var(--color-text-muted)]">Loading…</p>}

      {overview && (
        <>
          <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-6">
            <div className="flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[var(--color-brand-500)]/15 text-[var(--color-brand-400)]">
                  <Code2 size={18} />
                </div>
                <div>
                  <p className="text-sm font-semibold text-[var(--color-text)]">Coding test</p>
                  <p className="text-xs text-[var(--color-text-muted)]">
                    2 Python problems with hidden tests ·{" "}
                    {overview.coding_best === null
                      ? "not taken yet"
                      : `best ${overview.coding_best}%`}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setMode({ kind: "coding" })}
                className="rounded-[var(--radius-md)] bg-[var(--color-brand-500)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-600)]"
              >
                {overview.coding_best === null ? "Start" : "Retake"}
              </button>
            </div>
          </div>

          <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-6">
            <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
              <ListChecks size={14} /> Skill quizzes · pass mark {overview.verified_at}%
            </p>
            {overview.skills.length === 0 && (
              <p className="mt-4 text-sm text-[var(--color-text-faint)]">
                Your profile has no skills yet. Upload a resume on My Profile first.
              </p>
            )}
            <div className="mt-4 divide-y divide-[var(--color-border)]">
              {overview.skills.map((s) => (
                <div key={s.skill} className="flex items-center justify-between gap-4 py-3">
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-[var(--color-text)] first-letter:uppercase">{s.skill}</span>
                    {s.verified && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-[var(--color-success)]/15 px-2 py-0.5 text-[11px] font-medium text-[var(--color-success)]">
                        <BadgeCheck size={12} /> verified
                      </span>
                    )}
                    {s.best_score !== null && !s.verified && (
                      <span className="text-[11px] text-[var(--color-text-faint)]">
                        best {s.best_score}%
                      </span>
                    )}
                  </div>
                  <button
                    onClick={() => setMode({ kind: "quiz", skill: s.skill })}
                    className="rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-1.5 text-xs text-[var(--color-text)] hover:bg-white/5"
                  >
                    {s.best_score === null ? "Verify" : "Retake"}
                  </button>
                </div>
              ))}
            </div>
            <p className="mt-4 text-xs text-[var(--color-text-faint)]">
              Limits: {overview.limits.quiz_per_skill_per_day} quiz attempts per skill and{" "}
              {overview.limits.coding_per_day} coding attempts per day.
            </p>
          </div>
        </>
      )}
    </div>
  );
}