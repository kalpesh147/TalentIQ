import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { BadgeCheck, Search, MapPin, Sparkles, X } from "lucide-react";
import { useAuthStore } from "../store/authStore";
import {
  copilotSearch,
  fetchCandidates,
  type CandidateList,
  type CandidateSummary,
  type CopilotResult,
} from "../api/recruiter";

const EXAMPLES = [
  "Find top AI developers from Delhi",
  "Find React developers with hackathon experience",
  "Find candidates skilled in GenAI and open source",
];

function scoreTone(score: number): string {
  if (score >= 65) {
    return "text-[var(--color-success)] bg-[var(--color-success)]/10 border-[var(--color-success)]/30";
  }
  if (score >= 45) {
    return "text-[var(--color-brand-400)] bg-[var(--color-brand-500)]/10 border-[var(--color-brand-500)]/30";
  }
  return "text-[var(--color-warning)] bg-[var(--color-warning)]/10 border-[var(--color-warning)]/30";
}

function initials(name: string): string {
  return name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

const selectClass =
  "rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-3 py-2 text-sm text-[var(--color-text)] outline-none focus:border-[var(--color-brand-500)]";

function Chip({
  children,
  tone = "brand",
}: {
  children: ReactNode;
  tone?: "brand" | "accent" | "neutral";
}) {
  const tones = {
    brand: "bg-[var(--color-brand-500)]/15 text-[var(--color-brand-400)]",
    accent: "bg-[var(--color-accent-500)]/15 text-[var(--color-accent-500)]",
    neutral: "bg-white/5 text-[var(--color-text-muted)]",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

function Understanding({ result }: { result: CopilotResult }) {
  const f = result.filters;
  const anyShown = f.skills_any.slice(0, 4);
  const anyExtra = f.skills_any.length - anyShown.length;

  return (
    <div className="glass-panel rounded-[var(--radius-xl)] p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
          What the copilot understood
        </p>
        <span className="text-[11px] text-[var(--color-text-faint)]">
          {result.parsed_by === "llm" ? "Read by AI" : "Keyword mode (AI unavailable)"}
        </span>
      </div>

      {result.has_filters ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {f.skills_all.map((skill) => (
            <Chip key={`all-${skill}`}>{skill}</Chip>
          ))}
          {anyShown.length > 0 && (
            <Chip tone="accent">
              any of: {anyShown.join(", ")}
              {anyExtra > 0 && ` +${anyExtra} more`}
            </Chip>
          )}
          {f.location && (
            <Chip tone="neutral">
              <MapPin size={12} /> {f.location}
            </Chip>
          )}
          {f.min_score > 0 && <Chip tone="neutral">score {f.min_score}+</Chip>}
          {f.min_hackathons > 0 && (
            <Chip tone="neutral">
              {f.min_hackathons}+ hackathon{f.min_hackathons === 1 ? "" : "s"}
            </Chip>
          )}
          {f.keywords.map((keyword) => (
            <Chip key={`kw-${keyword}`} tone="neutral">
              mentions "{keyword}"
            </Chip>
          ))}
        </div>
      ) : (
        <p className="mt-3 text-sm text-[var(--color-text-muted)]">
          I couldn't turn that into a search. Try naming a skill, a city or a minimum score, for
          example "Python developers from Pune with score above 50".
        </p>
      )}
    </div>
  );
}

function CandidateCard({ c, index }: { c: CandidateSummary; index: number }) {
  const matched = c.matched_skills ?? [];
  const verified = c.verified_skills ?? [];
  const shown = [...new Set([...matched, ...verified, ...c.top_skills])].slice(0, 6);
  const extra = c.skill_count - shown.length;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: Math.min(index, 8) * 0.04 }}
    >
      <Link
        to={`/candidates/${c.user_id}`}
        className="glass-panel flex items-center gap-5 rounded-[var(--radius-xl)] p-5 transition-colors hover:border-[var(--color-border-strong)]"
      >
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-[var(--color-brand-500)]/20 text-sm font-semibold text-[var(--color-brand-400)]">
          {initials(c.full_name)}
        </div>

        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-[var(--color-text)]">{c.full_name}</p>
          <p className="truncate text-xs text-[var(--color-text-muted)]">
            {c.headline || "No headline yet"}
          </p>
          {c.location && (
            <p className="mt-1 flex items-center gap-1 text-xs text-[var(--color-text-faint)]">
              <MapPin size={12} className="shrink-0" />
              {c.location}
            </p>
          )}
          <div className="mt-3 flex flex-wrap gap-1.5">
            {shown.map((skill) => (
              <span
                key={skill}
                className={
                  matched.includes(skill)
                    ? "rounded-full border border-[var(--color-accent-500)]/40 bg-[var(--color-accent-500)]/15 px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-accent-500)]"
                    : "rounded-full bg-[var(--color-brand-500)]/15 px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-brand-400)]"
                }
              >
                {verified.includes(skill) && (
                  <BadgeCheck size={11} className="mr-1 inline text-[var(--color-success)]" />
                )}
                {skill}
              </span>
            ))}
            {extra > 0 && (
              <span className="px-1 text-[11px] text-[var(--color-text-faint)]">+{extra}</span>
            )}
          </div>
        </div>

        <div className="hidden shrink-0 gap-6 text-center md:flex">
          <div>
            <p className="text-sm font-semibold text-[var(--color-text)]">{c.github_repos}</p>
            <p className="text-[11px] text-[var(--color-text-muted)]">Repos</p>
          </div>
          <div>
            <p className="text-sm font-semibold text-[var(--color-text)]">{c.github_stars}</p>
            <p className="text-[11px] text-[var(--color-text-muted)]">Stars</p>
          </div>
          <div>
            <p className="text-sm font-semibold text-[var(--color-text)]">{c.hackathon_count}</p>
            <p className="text-[11px] text-[var(--color-text-muted)]">Hackathons</p>
          </div>
        </div>

        <div
          className={`flex h-16 w-16 shrink-0 flex-col items-center justify-center rounded-[var(--radius-lg)] border ${scoreTone(c.overall)}`}
        >
          <span className="text-xl font-bold leading-none">{c.overall}</span>
          <span className="mt-1 text-[10px] leading-none opacity-80">{c.label}</span>
        </div>
      </Link>
    </motion.div>
  );
}

export default function RecruiterDashboardPage() {
  const user = useAuthStore((s) => s.user);

  // Browse mode (filters)
  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [sort, setSort] = useState<"score" | "name">("score");
  const [data, setData] = useState<CandidateList | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Copilot mode
  const [copilotInput, setCopilotInput] = useState("");
  const [copilot, setCopilot] = useState<CopilotResult | null>(null);
  const [copilotLoading, setCopilotLoading] = useState(false);
  const [copilotError, setCopilotError] = useState<string | null>(null);
  const latestRequest = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => { setLoading(true); setDebouncedQ(q.trim()); }, 250);
    return () => clearTimeout(timer);
  }, [q]);

  useEffect(() => {
    let cancelled = false;
    fetchCandidates({ q: debouncedQ, minScore, sort })
      .then((result) => {
        if (cancelled) return;
        setData(result);
        setError(null);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load candidates.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [debouncedQ, minScore, sort]);

  async function runCopilot(query: string) {
    const text = query.trim();
    if (text.length < 2) return;

    const requestId = ++latestRequest.current;
    setCopilotLoading(true);
    setCopilotError(null);
    try {
      const result = await copilotSearch(text);
      if (requestId === latestRequest.current) setCopilot(result);
    } catch (err) {
      if (requestId !== latestRequest.current) return;
      const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
      setCopilotError(
        typeof detail === "string"
          ? detail
          : "Copilot search failed. Clear the search to browse with filters."
      );
    } finally {
      if (requestId === latestRequest.current) setCopilotLoading(false);
    }
  }

  function clearCopilot() {
    latestRequest.current++;
    setCopilot(null);
    setCopilotInput("");
    setCopilotError(null);
    setCopilotLoading(false);
  }

  function applyExample(text: string) {
    setCopilotInput(text);
    void runCopilot(text);
  }

  const showCopilotList = copilot !== null && copilot.has_filters;
  const items = copilot ? (showCopilotList ? copilot.items : []) : data?.items ?? [];
  const total = copilot ? (showCopilotList ? copilot.total : 0) : data?.total ?? 0;

  return (
    <div className="mx-auto max-w-4xl">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--color-text)]">Candidates</h1>
        <p className="mt-1 text-sm text-[var(--color-text-muted)]">
          Welcome, {user?.full_name?.split(" ")[0]}.{" "}
          {copilot
            ? showCopilotList
              ? `${total} candidate${total === 1 ? "" : "s"} match your search.`
              : ""
            : data
              ? `${total} candidate${total === 1 ? "" : "s"} match.`
              : ""}
        </p>
      </div>

      {/* Copilot */}
      <div className="glass-panel relative mt-6 overflow-hidden rounded-[var(--radius-xl)] p-5">
        <div className="absolute -left-16 -top-16 h-40 w-40 rounded-full bg-[var(--color-brand-600)]/20 blur-[70px]" />
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void runCopilot(copilotInput);
          }}
          className="relative flex flex-wrap items-center gap-3"
        >
          <div className="relative min-w-[240px] flex-1">
            <Sparkles
              size={16}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-brand-400)]"
            />
            <input
              value={copilotInput}
              onChange={(e) => setCopilotInput(e.target.value)}
              maxLength={300}
              aria-label="Ask the recruiter copilot"
              placeholder="Ask the copilot: Find React developers from Pune with hackathon experience"
              className="w-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 py-2.5 pl-9 pr-3 text-sm text-[var(--color-text)] outline-none placeholder:text-[var(--color-text-faint)] focus:border-[var(--color-brand-500)]"
            />
          </div>
          <button
            type="submit"
            disabled={copilotLoading || copilotInput.trim().length < 2}
            className="glow rounded-[var(--radius-md)] bg-[var(--color-brand-600)] px-5 py-2.5 text-sm font-medium text-white hover:bg-[var(--color-brand-700)] disabled:opacity-60"
          >
            {copilotLoading ? "Searching..." : "Ask copilot"}
          </button>
          {copilot && (
            <button
              type="button"
              onClick={clearCopilot}
              className="inline-flex items-center gap-1.5 rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2.5 text-sm text-[var(--color-text-muted)] hover:bg-white/5 hover:text-[var(--color-text)]"
            >
              <X size={14} /> Clear
            </button>
          )}
        </form>

        {!copilot && (
          <div className="relative mt-3 flex flex-wrap items-center gap-2">
            <span className="text-xs text-[var(--color-text-faint)]">Try:</span>
            {EXAMPLES.map((example) => (
              <button
                key={example}
                type="button"
                onClick={() => applyExample(example)}
                disabled={copilotLoading}
                className="rounded-full border border-[var(--color-border)] px-3 py-1 text-xs text-[var(--color-text-muted)] hover:border-[var(--color-border-strong)] hover:text-[var(--color-text)] disabled:opacity-60"
              >
                {example}
              </button>
            ))}
          </div>
        )}

        {copilotError && (
          <p className="relative mt-3 rounded-[var(--radius-md)] border border-[var(--color-danger)]/30 bg-[var(--color-danger)]/10 px-4 py-2 text-sm text-[var(--color-danger)]">
            {copilotError}
          </p>
        )}
      </div>

      {copilot && (
        <div className="mt-4">
          <Understanding result={copilot} />
        </div>
      )}

      {/* Browse filters (hidden while a copilot search is showing) */}
      {!copilot && (
        <div className="glass-panel mt-4 flex flex-wrap items-center gap-3 rounded-[var(--radius-xl)] p-4">
          <div className="relative min-w-[220px] flex-1">
            <Search
              size={16}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-faint)]"
            />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search name, skill, location, headline..."
              className="w-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 py-2 pl-9 pr-3 text-sm text-[var(--color-text)] outline-none placeholder:text-[var(--color-text-faint)] focus:border-[var(--color-brand-500)]"
            />
          </div>
          <select
            value={minScore}
            onChange={(e) => { setLoading(true); setMinScore(Number(e.target.value)); }}
            className={selectClass}
          >
            <option className="bg-[var(--color-surface)]" value={0}>Any score</option>
            <option className="bg-[var(--color-surface)]" value={30}>Score 30+</option>
            <option className="bg-[var(--color-surface)]" value={45}>Score 45+</option>
            <option className="bg-[var(--color-surface)]" value={60}>Score 60+</option>
            <option className="bg-[var(--color-surface)]" value={75}>Score 75+</option>
          </select>
          <select
            value={sort}
            onChange={(e) => { setLoading(true); setSort(e.target.value as "score" | "name"); }}
            className={selectClass}
          >
            <option className="bg-[var(--color-surface)]" value="score">Best score first</option>
            <option className="bg-[var(--color-surface)]" value="name">Name A-Z</option>
          </select>
        </div>
      )}

      {!copilot && error && (
        <p className="mt-6 rounded-[var(--radius-md)] border border-[var(--color-danger)]/30 bg-[var(--color-danger)]/10 px-4 py-2 text-sm text-[var(--color-danger)]">
          {error}
        </p>
      )}

      <div className="mt-6 space-y-3">
        {!copilot && loading && !data && (
          <p className="text-sm text-[var(--color-text-muted)]">Loading candidates...</p>
        )}

        {((!copilot && data && items.length === 0 && !loading) ||
          (showCopilotList && items.length === 0)) && (
          <div className="glass-panel rounded-[var(--radius-xl)] p-8 text-center text-sm text-[var(--color-text-muted)]">
            {copilot
              ? "No candidate matches all of these conditions. Try removing one."
              : "No candidates match these filters."}
          </div>
        )}

        {items.map((c, i) => (
          <CandidateCard key={c.user_id} c={c} index={i} />
        ))}
      </div>
    </div>
  );
}