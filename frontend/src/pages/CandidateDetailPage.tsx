import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Award, BadgeCheck, ExternalLink, MapPin, Trophy } from "lucide-react";
import { fetchCandidate, type CandidateDetail } from "../api/recruiter";
import ScoreCard from "../components/ScoreCard";
import IntegrityPanel from "../components/IntegrityPanel";
import { fetchCandidateIntegrity, type IntegrityReport } from "../api/integrity";

function safeUrl(url: string | null): string | null {
  if (!url) return null;
  return /^https?:\/\//i.test(url) ? url : null;
}

function initials(name: string): string {
  return name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export default function CandidateDetailPage() {
  const { id } = useParams<{ id: string }>();
  // Results are stored with the id they belong to. Loading is then "no result for
  // the current id yet", which also resets correctly when moving between candidates.
  const [result, setResult] = useState<{
    id: string;
    detail: CandidateDetail | null;
    error: string | null;
  } | null>(null);
  const [integrityResult, setIntegrityResult] = useState<{
    id: string;
    report: IntegrityReport | null;
  } | null>(null);

  const current = result && result.id === id ? result : null;
  const loading = Boolean(id) && current === null;
  const detail = current?.detail ?? null;
  const error = current?.error ?? null;
  const integrity = integrityResult && integrityResult.id === id ? integrityResult.report : null;

  useEffect(() => {
    if (!id) return;
    fetchCandidateIntegrity(id)
      .then((report) => setIntegrityResult({ id, report }))
      .catch(() => setIntegrityResult({ id, report: null }));
  }, [id]);

  useEffect(() => {
    if (!id) return;
    fetchCandidate(id)
      .then((d) => setResult({ id, detail: d, error: null }))
      .catch((err) => {
        const status = err?.response?.status;
        setResult({
          id,
          detail: null,
          error:
            status === 403
              ? "You don't have permission to view candidates."
              : status === 404
                ? "Candidate not found."
                : "Could not load this candidate.",
        });
      });
  }, [id]);

  const backLink = (
    <Link
      to="/dashboard"
      className="inline-flex items-center gap-1.5 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
    >
      <ArrowLeft size={16} /> Back to candidates
    </Link>
  );

  if (loading) {
    return <div className="text-[var(--color-text-muted)]">Loading candidate...</div>;
  }

  if (error || !detail) {
    return (
      <div className="mx-auto max-w-4xl space-y-4">
        {backLink}
        <p className="rounded-[var(--radius-md)] border border-[var(--color-danger)]/30 bg-[var(--color-danger)]/10 px-4 py-2 text-sm text-[var(--color-danger)]">
          {error ?? "Could not load this candidate."}
        </p>
      </div>
    );
  }

  const { user, profile, score } = detail;
  const gh = profile.github_stats as {
    original_repo_count?: number;
    total_stars?: number;
    followers?: number;
    account_age_days?: number;
    top_languages?: string[];
  };
  const portfolio = safeUrl(profile.portfolio_url);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {backLink}

      <div className="glass-panel relative overflow-hidden rounded-[var(--radius-xl)] p-6">
        <div className="absolute -right-16 -top-16 h-48 w-48 rounded-full bg-[var(--color-brand-600)]/20 blur-[80px]" />
        <div className="relative flex items-start gap-5">
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-[var(--color-brand-500)]/20 text-lg font-semibold text-[var(--color-brand-400)]">
            {initials(user.full_name)}
          </div>
          <div className="min-w-0 flex-1">
            <h1 className="text-2xl font-semibold text-[var(--color-text)]">{user.full_name}</h1>
            <p className="mt-1 text-sm text-[var(--color-text-muted)]">
              {profile.headline || "No headline yet"}
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[var(--color-text-faint)]">
              {profile.location && (
                <span className="inline-flex items-center gap-1">
                  <MapPin size={12} /> {profile.location}
                </span>
              )}
              <a
                href={`mailto:${user.email}`}
                className="text-[var(--color-brand-400)] hover:underline"
              >
                {user.email}
              </a>
              {portfolio && (
                <a
                  href={portfolio}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-[var(--color-brand-400)] hover:underline"
                >
                  Portfolio <ExternalLink size={12} />
                </a>
              )}
            </div>
            {profile.bio && (
              <p className="mt-4 text-sm text-[var(--color-text-muted)]">{profile.bio}</p>
            )}
          </div>
        </div>
      </div>

      <ScoreCard score={score} />

      {integrity && <IntegrityPanel report={integrity} audience="recruiter" />}

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <div className="glass-panel rounded-[var(--radius-xl)] p-6">
          <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
            GitHub
          </p>
          {profile.github_synced_at ? (
            <>
              <p className="mt-1 text-sm text-[var(--color-text)]">@{profile.github_username}</p>
              <div className="mt-4 grid grid-cols-2 gap-4">
                <div>
                  <p className="text-xl font-semibold text-[var(--color-text)]">
                    {gh.original_repo_count ?? 0}
                  </p>
                  <p className="text-xs text-[var(--color-text-muted)]">Original repos</p>
                </div>
                <div>
                  <p className="text-xl font-semibold text-[var(--color-text)]">
                    {gh.total_stars ?? 0}
                  </p>
                  <p className="text-xs text-[var(--color-text-muted)]">Stars</p>
                </div>
                <div>
                  <p className="text-xl font-semibold text-[var(--color-text)]">
                    {gh.followers ?? 0}
                  </p>
                  <p className="text-xs text-[var(--color-text-muted)]">Followers</p>
                </div>
                <div>
                  <p className="text-xl font-semibold text-[var(--color-text)]">
                    {gh.account_age_days ?? 0}
                  </p>
                  <p className="text-xs text-[var(--color-text-muted)]">Account age (days)</p>
                </div>
              </div>
              {gh.top_languages && gh.top_languages.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {gh.top_languages.map((lang) => (
                    <span
                      key={lang}
                      className="rounded-full bg-white/5 px-2.5 py-0.5 text-[11px] text-[var(--color-text-muted)]"
                    >
                      {lang}
                    </span>
                  ))}
                </div>
              )}
            </>
          ) : (
            <p className="mt-2 text-sm text-[var(--color-text-faint)]">GitHub not synced yet.</p>
          )}
        </div>

        <div className="glass-panel rounded-[var(--radius-xl)] p-6">
          <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
            Skills ({profile.skills.length})
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            {profile.skills.map((skill) => {
              const proof = detail.verification?.verified_skills?.find(
                (v) => v.skill === skill.toLowerCase()
              );
              return (
                <span
                  key={skill}
                  title={proof ? `Verified by quiz: ${proof.score}%` : undefined}
                  className="rounded-full bg-[var(--color-brand-500)]/15 px-3 py-1 text-xs font-medium text-[var(--color-brand-400)]"
                >
                  {proof && (
                    <BadgeCheck size={12} className="mr-1 inline text-[var(--color-success)]" />
                  )}
                  {skill}
                </span>
              );
            })}
            {profile.skills.length === 0 && (
              <p className="text-sm text-[var(--color-text-faint)]">No skills detected yet.</p>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <div className="glass-panel rounded-[var(--radius-xl)] p-6">
          <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
            <Trophy size={14} /> Hackathons ({profile.hackathons.length})
          </p>
          <div className="mt-4 space-y-4">
            {profile.hackathons.map((h) => {
              const link = safeUrl(h.project_url);
              return (
                <div key={h.id}>
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-sm font-medium text-[var(--color-text)]">{h.name}</p>
                    {h.position && (
                      <span className="shrink-0 rounded-full bg-[var(--color-success)]/10 px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-success)]">
                        {h.position}
                      </span>
                    )}
                  </div>
                  {h.project_name && (
                    <p className="mt-0.5 text-xs text-[var(--color-text-muted)]">
                      {h.project_name}
                    </p>
                  )}
                  {h.description && (
                    <p className="mt-1 text-xs text-[var(--color-text-faint)]">{h.description}</p>
                  )}
                  {link && (
                    <a
                      href={link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-1 inline-flex items-center gap-1 text-xs text-[var(--color-brand-400)] hover:underline"
                    >
                      Project <ExternalLink size={11} />
                    </a>
                  )}
                </div>
              );
            })}
            {profile.hackathons.length === 0 && (
              <p className="text-sm text-[var(--color-text-faint)]">No hackathons listed.</p>
            )}
          </div>
        </div>

        <div className="glass-panel rounded-[var(--radius-xl)] p-6">
          <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
            <Award size={14} /> Certificates ({profile.certificates.length})
          </p>
          <div className="mt-4 space-y-4">
            {profile.certificates.map((c) => {
              const link = safeUrl(c.credential_url);
              return (
                <div key={c.id}>
                  <p className="text-sm font-medium text-[var(--color-text)]">{c.name}</p>
                  <p className="mt-0.5 text-xs text-[var(--color-text-muted)]">
                    {[c.issuer, c.issue_date].filter(Boolean).join(" · ")}
                  </p>
                  {link && (
                    <a
                      href={link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-1 inline-flex items-center gap-1 text-xs text-[var(--color-brand-400)] hover:underline"
                    >
                      Credential <ExternalLink size={11} />
                    </a>
                  )}
                </div>
              );
            })}
            {profile.certificates.length === 0 && (
              <p className="text-sm text-[var(--color-text-faint)]">No certificates listed.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}