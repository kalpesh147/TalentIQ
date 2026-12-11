import { useEffect, useState } from "react";
import type { KeyboardEvent } from "react";
import { ArrowLeft, CheckCircle2, Play, XCircle } from "lucide-react";
import {
  apiError,
  runCoding,
  startCoding,
  submitCoding,
  type CodingAttempt,
  type CodingResult,
  type RunResult,
} from "../api/assessments";

const show = (v: unknown) => JSON.stringify(v);

function TestRow({
  args,
  expected,
  ok,
  got,
  error,
}: {
  args: unknown[];
  expected: unknown;
  ok?: boolean;
  got?: string | null;
  error?: string | null;
}) {
  return (
    <div className="rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 font-mono text-xs">
      <div className="flex items-start gap-2">
        {ok === undefined ? null : ok ? (
          <CheckCircle2 size={14} className="mt-0.5 shrink-0 text-[var(--color-success)]" />
        ) : (
          <XCircle size={14} className="mt-0.5 shrink-0 text-[var(--color-danger)]" />
        )}
        <div className="min-w-0 break-all text-[var(--color-text-muted)]">
          <div>input: {args.map(show).join(", ")}</div>
          <div>expected: {show(expected)}</div>
          {ok === false && (
            <div className="text-[var(--color-danger)]">
              {error ? error : `got: ${got ?? "nothing"}`}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function CodingRunner({ onExit }: { onExit: () => void }) {
  const [attempt, setAttempt] = useState<CodingAttempt | null>(null);
  const [codes, setCodes] = useState<Record<string, string>>({});
  const [active, setActive] = useState(0);
  const [runs, setRuns] = useState<Record<string, RunResult>>({});
  const [result, setResult] = useState<CodingResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<"" | "run" | "submit">("");

  useEffect(() => {
    let cancelled = false;
    startCoding()
      .then((a) => {
        if (cancelled) return;
        setAttempt(a);
        setCodes(Object.fromEntries(a.problems.map((p) => [p.id, p.starter])));
      })
      .catch((err) => {
        if (!cancelled) setError(apiError(err, "Could not start the coding test."));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const problem = attempt?.problems[active];

  async function handleRun() {
    if (!attempt || !problem) return;
    setBusy("run");
    setError("");
    try {
      const out = await runCoding(attempt.id, problem.id, codes[problem.id] ?? "");
      setRuns((prev) => ({ ...prev, [problem.id]: out }));
    } catch (err) {
      setError(apiError(err, "Could not run your code."));
    } finally {
      setBusy("");
    }
  }

  async function handleSubmit() {
    if (!attempt) return;
    if (!window.confirm("Submit both solutions? You cannot change them afterwards.")) return;
    setBusy("submit");
    setError("");
    try {
      setResult(await submitCoding(attempt.id, codes));
    } catch (err) {
      setError(apiError(err, "Could not submit your solutions."));
    } finally {
      setBusy("");
    }
  }

  function handleKey(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key !== "Tab" || !problem) return;
    e.preventDefault();
    const el = e.currentTarget;
    const { selectionStart: s, selectionEnd: end, value } = el;
    const next = value.slice(0, s) + "    " + value.slice(end);
    setCodes((prev) => ({ ...prev, [problem.id]: next }));
    requestAnimationFrame(() => el.setSelectionRange(s + 4, s + 4));
  }

  const run = problem ? runs[problem.id] : undefined;

  return (
    <div className="mx-auto max-w-4xl">
      <button
        onClick={onExit}
        className="mb-4 flex items-center gap-1.5 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
      >
        <ArrowLeft size={16} /> Back
      </button>
      <h1 className="text-2xl font-bold text-[var(--color-text)]">Coding test</h1>

      {loading && <p className="mt-6 text-sm text-[var(--color-text-muted)]">Setting up your problems…</p>}
      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}

      {attempt && !result && problem && (
        <>
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            Write Python. Allowed imports: math, collections, itertools, heapq, bisect, re,
            functools, string. Your score is the share of tests that pass, including hidden ones.
          </p>

          <div className="mt-5 flex gap-2">
            {attempt.problems.map((p, i) => (
              <button
                key={p.id}
                onClick={() => setActive(i)}
                className={`rounded-[var(--radius-md)] px-4 py-2 text-sm font-medium ${
                  i === active
                    ? "bg-[var(--color-brand-500)]/20 text-[var(--color-brand-400)]"
                    : "text-[var(--color-text-muted)] hover:bg-white/5"
                }`}
              >
                {i + 1}. {p.title}
              </button>
            ))}
          </div>

          <div className="glass-panel mt-4 rounded-[var(--radius-xl)] p-5">
            <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-faint)]">
              {problem.difficulty}
            </p>
            <p className="mt-2 text-sm text-[var(--color-text)]">{problem.statement}</p>
            <p className="mt-4 text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
              Examples
            </p>
            <div className="mt-2 space-y-2">
              {problem.visible_tests.map((t, i) => (
                <TestRow key={i} args={t.args} expected={t.expected} />
              ))}
            </div>
            <p className="mt-2 text-xs text-[var(--color-text-faint)]">
              {problem.hidden_test_count} more tests are hidden.
            </p>
          </div>

          <textarea
            value={codes[problem.id] ?? ""}
            onChange={(e) => setCodes((prev) => ({ ...prev, [problem.id]: e.target.value }))}
            onKeyDown={handleKey}
            spellCheck={false}
            rows={14}
            className="mt-4 w-full rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-black/30 p-4 font-mono text-sm text-[var(--color-text)] outline-none focus:border-[var(--color-brand-500)]/60"
          />

          <div className="mt-3 flex items-center gap-3">
            <button
              onClick={handleRun}
              disabled={busy !== ""}
              className="flex items-center gap-2 rounded-[var(--radius-md)] border border-[var(--color-border)] px-4 py-2 text-sm text-[var(--color-text)] hover:bg-white/5 disabled:opacity-50"
            >
              <Play size={14} /> {busy === "run" ? "Running…" : "Run examples"}
            </button>
            <button
              onClick={handleSubmit}
              disabled={busy !== ""}
              className="rounded-[var(--radius-md)] bg-[var(--color-brand-500)] px-5 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-600)] disabled:opacity-50"
            >
              {busy === "submit" ? "Checking all tests…" : "Submit both"}
            </button>
          </div>

          {run && (
            <div className="mt-4 space-y-2">
              {run.error && <p className="text-sm text-[var(--color-danger)]">{run.error}</p>}
              {run.timed_out && (
                <p className="text-sm text-[var(--color-warning)]">Time limit exceeded (5 seconds).</p>
              )}
              {run.tests.map((t, i) => (
                <TestRow key={i} {...t} />
              ))}
            </div>
          )}
        </>
      )}

      {result && (
        <>
          <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-6 text-center">
            <p className="text-4xl font-bold text-[var(--color-text)]">{result.score}%</p>
            <p className="mt-1 text-sm text-[var(--color-text-muted)]">average over both problems</p>
          </div>
          <div className="mt-6 space-y-4">
            {result.problems.map((p) => (
              <div key={p.id} className="glass-panel rounded-[var(--radius-xl)] p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold text-[var(--color-text)]">{p.title}</p>
                  <p className="text-sm text-[var(--color-text-muted)]">
                    {p.passed} of {p.total} tests · {p.score}%
                  </p>
                </div>
                {p.error && <p className="mt-2 text-xs text-[var(--color-danger)]">{p.error}</p>}
                {p.timed_out && (
                  <p className="mt-2 text-xs text-[var(--color-warning)]">
                    Your code hit the time limit. Look for a faster approach.
                  </p>
                )}
                <p className="mt-2 text-xs text-[var(--color-text-faint)]">
                  Hidden tests passed: {p.hidden_passed} of {p.hidden_total}
                </p>
              </div>
            ))}
          </div>
          <button
            onClick={onExit}
            className="mt-6 rounded-[var(--radius-md)] border border-[var(--color-border)] px-5 py-2.5 text-sm text-[var(--color-text)] hover:bg-white/5"
          >
            Done
          </button>
        </>
      )}
    </div>
  );
}