import { useEffect, useState } from "react";
import { ArrowLeft, BadgeCheck, CheckCircle2, XCircle } from "lucide-react";
import RichText from "./RichText";
import {
  apiError,
  startQuiz,
  submitQuiz,
  type Quiz,
  type QuizResult,
} from "../api/assessments";

const LEVEL_TONE: Record<string, string> = {
  basic: "text-[var(--color-success)]",
  intermediate: "text-[var(--color-brand-400)]",
  advanced: "text-[var(--color-warning)]",
};

export default function QuizRunner({ skill, onExit }: { skill: string; onExit: () => void }) {
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [answers, setAnswers] = useState<(number | null)[]>([]);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    startQuiz(skill)
      .then((q) => {
        if (cancelled) return;
        setQuiz(q);
        setAnswers(q.questions.map(() => null));
      })
      .catch((err) => {
        if (!cancelled) setError(apiError(err, "Could not start the quiz."));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [skill]);

  async function handleSubmit() {
    if (!quiz) return;
    setSubmitting(true);
    setError("");
    try {
      setResult(await submitQuiz(quiz.id, answers));
    } catch (err) {
      setError(apiError(err, "Could not submit the quiz."));
    } finally {
      setSubmitting(false);
    }
  }

  const answered = answers.filter((a) => a !== null).length;

  return (
    <div className="mx-auto max-w-3xl">
      <button
        onClick={onExit}
        className="mb-4 flex items-center gap-1.5 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
      >
        <ArrowLeft size={16} /> Back
      </button>

      <h1 className="text-2xl font-bold text-[var(--color-text)] first-letter:uppercase">{skill} quiz</h1>

      {loading && (
        <p className="mt-6 text-sm text-[var(--color-text-muted)]">
          Writing your questions… this can take a few seconds.
        </p>
      )}
      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}

      {quiz && !result && (
        <>
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            5 questions · pick one answer each · you need 4 of 5 to verify this skill.
          </p>
          <div className="mt-6 space-y-5">
            {quiz.questions.map((q, i) => (
              <div key={i} className="glass-panel rounded-[var(--radius-xl)] p-5">
                <p className="text-xs font-medium uppercase tracking-wide">
                  <span className="text-[var(--color-text-faint)]">Question {i + 1} · </span>
                  <span className={LEVEL_TONE[q.level]}>{q.level}</span>
                </p>
                <div className="mt-2 text-sm font-medium text-[var(--color-text)]">
                  <RichText text={q.question} />
                </div>
                <div className="mt-3 space-y-2">
                  {q.options.map((opt, j) => (
                    <label
                      key={j}
                      className={`flex cursor-pointer items-start gap-3 rounded-[var(--radius-md)] border px-3 py-2 text-sm ${
                        answers[i] === j
                          ? "border-[var(--color-brand-500)]/60 bg-[var(--color-brand-500)]/10 text-[var(--color-text)]"
                          : "border-[var(--color-border)] text-[var(--color-text-muted)] hover:bg-white/5"
                      }`}
                    >
                      <input
                        type="radio"
                        name={`q${i}`}
                        checked={answers[i] === j}
                        onChange={() =>
                          setAnswers((prev) => prev.map((a, k) => (k === i ? j : a)))
                        }
                        className="mt-0.5"
                      />
                      <span><RichText text={opt} /></span>
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </div>
          <div className="mt-6 flex items-center gap-4">
            <button
              onClick={handleSubmit}
              disabled={answered < quiz.questions.length || submitting}
              className="rounded-[var(--radius-md)] bg-[var(--color-brand-500)] px-5 py-2.5 text-sm font-medium text-white hover:bg-[var(--color-brand-600)] disabled:opacity-50"
            >
              {submitting ? "Submitting…" : "Submit answers"}
            </button>
            <span className="text-xs text-[var(--color-text-faint)]">
              {answered} of {quiz.questions.length} answered
            </span>
          </div>
        </>
      )}

      {result && (
        <>
          <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-6 text-center">
            <p className="text-4xl font-bold text-[var(--color-text)]">{result.score}%</p>
            <p className="mt-1 text-sm text-[var(--color-text-muted)]">
              {result.correct} of {result.total} correct
            </p>
            {result.verified ? (
              <p className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-[var(--color-success)]/15 px-3 py-1 text-sm font-medium text-[var(--color-success)]">
                <BadgeCheck size={16} /> {result.skill} verified
              </p>
            ) : (
              <p className="mt-3 text-sm text-[var(--color-text-muted)]">
                Not verified yet. You need 4 of 5. You can retake it with new questions.
              </p>
            )}
          </div>
          <div className="mt-6 space-y-4">
            {result.detail.map((d, i) => (
              <div key={i} className="glass-panel rounded-[var(--radius-xl)] p-5">
                <div className="flex items-start gap-2 text-sm font-medium text-[var(--color-text)]">
                  {d.correct ? (
                    <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-[var(--color-success)]" />
                  ) : (
                    <XCircle size={16} className="mt-0.5 shrink-0 text-[var(--color-danger)]" />
                  )}
                  <div className="min-w-0">
                    <RichText text={d.question} />
                  </div>
                </div>
                <p className="mt-2 text-xs text-[var(--color-text-muted)]">
                  Your answer:{" "}
                  {d.chosen === null ? "none" : <RichText text={d.options[d.chosen]} />}
                </p>
                {!d.correct && (
                  <p className="mt-1 text-xs text-[var(--color-success)]">
                    Correct answer: <RichText text={d.options[d.correct_index]} />
                  </p>
                )}
                {d.explanation && (
                  <p className="mt-2 text-xs text-[var(--color-text-faint)]">
                    <RichText text={d.explanation} />
                  </p>
                )}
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