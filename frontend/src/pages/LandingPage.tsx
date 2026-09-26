import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { ShieldCheck, Sparkles, MessagesSquare, ScanSearch, ChevronDown } from "lucide-react";
import HeroCanvas from "../components/three/HeroCanvas";

const FEATURES = [
  {
    icon: ShieldCheck,
    title: "Verified Talent Profiles",
    desc: "Resumes, GitHub activity, certificates and hackathon wins, unified into one real profile.",
  },
  {
    icon: Sparkles,
    title: "AI Talent Score",
    desc: "An objective score built from real technical signal, not self-reported claims.",
  },
  {
    icon: MessagesSquare,
    title: "Recruiter Copilot",
    desc: "Natural-language search across every verified candidate in the pool.",
  },
  {
    icon: ScanSearch,
    title: "Fraud Detection",
    desc: "Flags fake certificates, AI-generated resumes, and suspicious duplicate accounts.",
  },
];

export default function LandingPage() {
  return (
    <div className="relative min-h-screen overflow-hidden bg-[var(--color-bg)]">
      <HeroCanvas />

      {/* Nav */}
      <nav className="relative z-10 flex items-center justify-between px-8 py-6">
        <span className="text-lg font-bold tracking-tight text-[var(--color-text)]">
          Talent<span className="text-[var(--color-brand-400)]">IQ</span>
        </span>
        <div className="flex gap-3">
          <Link
            to="/login"
            className="rounded-[var(--radius-md)] px-4 py-2 text-sm font-medium text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
          >
            Log in
          </Link>
          <Link
            to="/register"
            className="rounded-[var(--radius-md)] bg-[var(--color-brand-600)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-700)]"
          >
            Sign up
          </Link>
        </div>
      </nav>

      {/* Hero content */}
      <div className="relative z-10 flex flex-col items-center px-6 pt-24 text-center md:pt-32">
        <motion.h1
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="max-w-3xl bg-gradient-to-b from-white to-[var(--color-brand-300)] bg-clip-text text-4xl font-extrabold tracking-tight text-transparent md:text-6xl"
        >
          Hire on proof, not paper.
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.15 }}
          className="mt-6 max-w-xl text-lg text-[var(--color-text-muted)]"
        >
          TalentIQ turns real GitHub activity, hackathon wins, and verified
          skills into one trusted score, so recruiters hire on evidence
          instead of resumes.
        </motion.p>
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
          className="mt-10 flex gap-4"
        >
          <Link
            to="/register"
            className="glow rounded-[var(--radius-lg)] bg-[var(--color-brand-600)] px-8 py-3 text-sm font-semibold text-white hover:bg-[var(--color-brand-700)]"
          >
            Get started
          </Link>
          <Link
            to="/login"
            className="glass-panel rounded-[var(--radius-lg)] px-8 py-3 text-sm font-semibold text-[var(--color-text)] hover:border-[var(--color-border-strong)]"
          >
            I already have an account
          </Link>
        </motion.div>

        <motion.div
          animate={{ y: [0, 8, 0] }}
          transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
          className="mt-20 text-[var(--color-text-faint)]"
        >
          <ChevronDown size={22} />
        </motion.div>
      </div>

      {/* Feature grid */}
      <div className="relative z-10 mx-auto mt-16 grid max-w-5xl grid-cols-1 gap-6 px-6 pb-24 md:grid-cols-2">
        {FEATURES.map((f, i) => (
          <motion.div
            key={f.title}
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5, delay: i * 0.1 }}
            className="glass-panel rounded-[var(--radius-xl)] p-6"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-[var(--radius-md)] bg-[var(--color-brand-500)]/15 text-[var(--color-brand-400)]">
              <f.icon size={20} strokeWidth={2} />
            </div>
            <h3 className="mt-4 text-base font-semibold text-[var(--color-text)]">
              {f.title}
            </h3>
            <p className="mt-2 text-sm text-[var(--color-text-muted)]">
              {f.desc}
            </p>
          </motion.div>
        ))}
      </div>
    </div>
  );
}