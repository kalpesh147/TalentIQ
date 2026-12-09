import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Code2, Award, Trophy, ArrowUpRight } from "lucide-react";
import { useAuthStore } from "../store/authStore";
import { fetchMyProfile } from "../api/profile";
import { fetchMyScore } from "../api/score";
import type { Profile } from "../types/profile";
import type { TalentScore } from "../types/score";
import RadialProgress from "../components/RadialProgress";
import AnimatedNumber from "../components/AnimatedNumber";
import ScoreCard from "../components/ScoreCard";
import IntegrityPanel from "../components/IntegrityPanel";
import { fetchMyIntegrity, type IntegrityReport } from "../api/integrity";

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [score, setScore] = useState<TalentScore | null>(null);
  const [integrity, setIntegrity] = useState<IntegrityReport | null>(null);
  const [loading, setLoading] = useState(user?.role === "candidate");

  useEffect(() => {
    if (user?.role !== "candidate") return;
    Promise.all([fetchMyProfile(), fetchMyScore()])
      .then(([p, s]) => {
        setProfile(p);
        setScore(s);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
    // Separate request: a failure here must not hide the rest of the dashboard.
    fetchMyIntegrity()
      .then(setIntegrity)
      .catch(() => setIntegrity(null));
  }, [user?.role]);

  const githubStats = profile?.github_stats as { public_repos?: number } | undefined;

  const checklist = [
    !!profile?.resume_file_path,
    !!profile?.github_synced_at,
    (profile?.certificates.length ?? 0) > 0,
    (profile?.hackathons.length ?? 0) > 0,
  ];
  const completionPct = Math.round(
    (checklist.filter(Boolean).length / checklist.length) * 100
  );

  if (user?.role !== "candidate") {
    return (
      <div className="mx-auto max-w-4xl">
        <h1 className="text-2xl font-semibold text-[var(--color-text)]">
          Welcome back, {user?.full_name?.split(" ")[0]}
        </h1>
        <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-6">
          <p className="text-sm text-[var(--color-text-muted)]">
            Recruiter and admin tools are coming soon.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl">
      {/* Hero */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="glass-panel relative flex items-center justify-between overflow-hidden rounded-[var(--radius-xl)] p-8"
      >
        <div className="absolute -right-20 -top-20 h-56 w-56 rounded-full bg-[var(--color-brand-600)]/20 blur-[90px]" />
        <div className="relative">
          <h1 className="text-2xl font-semibold text-[var(--color-text)] md:text-3xl">
            Welcome back, {user?.full_name?.split(" ")[0]}
          </h1>
          <p className="mt-2 text-sm text-[var(--color-text-muted)]">
            {user?.email} ·{" "}
            <span className="capitalize text-[var(--color-brand-400)]">{user?.role}</span>
          </p>
          {!loading && completionPct < 100 && (
            <Link
              to="/profile"
              className="mt-5 inline-flex items-center gap-1.5 text-sm font-medium text-[var(--color-brand-400)] hover:text-[var(--color-brand-300)]"
            >
              Finish your profile setup <ArrowUpRight size={15} />
            </Link>
          )}
        </div>
        {!loading && (
          <div className="relative hidden flex-col items-center md:flex">
            <RadialProgress percent={completionPct} />
            <span className="mt-2 text-xs text-[var(--color-text-muted)]">
              Profile strength
            </span>
          </div>
        )}
      </motion.div>

      {/* Talent Score */}
      {score && (
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.1 }}
          className="mt-6"
        >
          <ScoreCard score={score} />
        </motion.div>
      )}

      {integrity && (
        <div className="mt-6">
          <IntegrityPanel report={integrity} audience="candidate" />
        </div>
      )}

      {/* Asymmetric stat layout */}
      <div className="mt-6 grid grid-cols-1 gap-5 md:grid-cols-3">
        {/* Large skills card, spans 2 columns */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.2 }}
          className="glass-panel rounded-[var(--radius-xl)] p-6 md:col-span-2"
        >
          <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
            Detected skills
          </p>
          <p className="mt-2 text-4xl font-bold text-[var(--color-text)]">
            {loading ? "—" : <AnimatedNumber value={profile?.skills.length ?? 0} />}
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            {profile?.skills.slice(0, 10).map((skill) => (
              <span
                key={skill}
                className="rounded-full bg-[var(--color-brand-500)]/15 px-3 py-1 text-xs font-medium text-[var(--color-brand-400)]"
              >
                {skill}
              </span>
            ))}
            {(profile?.skills.length ?? 0) === 0 && !loading && (
              <p className="text-sm text-[var(--color-text-faint)]">
                Upload your resume to detect skills automatically.
              </p>
            )}
          </div>
        </motion.div>

        {/* Stacked smaller cards */}
        <div className="flex flex-col gap-5">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.3 }}
            className="glass-panel flex items-center gap-4 rounded-[var(--radius-xl)] p-5"
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center overflow-hidden rounded-[var(--radius-md)] bg-[var(--color-accent-500)]/15 text-[var(--color-accent-500)]">
              <Code2 size={20} className="shrink-0" />
            </div>
            <div>
              <p className="text-xl font-semibold text-[var(--color-text)]">
                {loading ? "—" : <AnimatedNumber value={githubStats?.public_repos ?? 0} />}
              </p>
              <p className="text-xs text-[var(--color-text-muted)]">GitHub repos</p>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.38 }}
            className="glass-panel grid flex-1 grid-cols-2 divide-x divide-[var(--color-border)] overflow-hidden rounded-[var(--radius-xl)]"
          >
            <div className="flex min-w-0 flex-col items-center justify-center gap-1 px-2 py-5 text-center">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-[var(--color-warning)]/30 bg-[var(--color-warning)]/10 text-[var(--color-warning)]">
                <Award size={18} className="shrink-0" />
              </div>
              <p className="mt-1 text-xl font-semibold text-[var(--color-text)]">
                {loading ? "—" : profile?.certificates.length ?? 0}
              </p>
              <p className="truncate text-xs text-[var(--color-text-muted)]">Certificates</p>
            </div>
            <div className="flex min-w-0 flex-col items-center justify-center gap-1 px-2 py-5 text-center">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-[var(--color-success)]/30 bg-[var(--color-success)]/10 text-[var(--color-success)]">
                <Trophy size={18} className="shrink-0" />
              </div>
              <p className="mt-1 text-xl font-semibold text-[var(--color-text)]">
                {loading ? "—" : profile?.hackathons.length ?? 0}
              </p>
              <p className="truncate text-xs text-[var(--color-text-muted)]">Hackathons</p>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
}