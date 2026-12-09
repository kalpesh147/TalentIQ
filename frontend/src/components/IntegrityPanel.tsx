import { Link } from "react-router-dom";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import type { IntegrityReport, Severity } from "../api/integrity";
import { priorityTone } from "./integrityTone";

const severityTone: Record<Severity, string> = {
  high: "text-[var(--color-danger)]",
  medium: "text-[var(--color-warning)]",
  low: "text-[var(--color-brand-400)]",
  info: "text-[var(--color-text-muted)]",
};

const severityLabel: Record<Severity, string> = {
  high: "High",
  medium: "Medium",
  low: "Low",
  info: "Note",
};

export default function IntegrityPanel({
  report,
  audience,
}: {
  report: IntegrityReport;
  audience: "recruiter" | "candidate";
}) {
  const clean = report.flags.length === 0;
  const Icon = clean ? ShieldCheck : ShieldAlert;

  return (
    <section className="glass-panel rounded-[var(--radius-xl)] p-6">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <Icon size={20} className={clean ? "text-[var(--color-success)]" : "text-[var(--color-warning)]"} />
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-muted)]">
              Profile integrity
            </p>
            <p className="mt-1 text-xs text-[var(--color-text-faint)]">
              {audience === "recruiter"
                ? "Automatic consistency checks. A flag is a question to ask, not proof of dishonesty."
                : "This is what a recruiter sees about your profile. Fix anything that is wrong, or add links that prove it."}
            </p>
          </div>
        </div>
        <span className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium ${priorityTone[report.priority]}`}>
          {report.priority === "None" ? "No flags" : `${report.priority} review priority`}
        </span>
      </div>

      {report.flags.length > 0 && (
        <ul className="mt-5 space-y-4">
          {report.flags.map((f) => (
            <li key={f.code} className="border-t border-[var(--color-border)] pt-4 first:border-t-0 first:pt-0">
              <div className="flex items-baseline gap-2">
                <span className={`text-[11px] font-semibold uppercase ${severityTone[f.severity]}`}>
                  {severityLabel[f.severity]}
                </span>
                <p className="text-sm font-medium text-[var(--color-text)]">{f.title}</p>
              </div>
              <p className="mt-1 text-xs text-[var(--color-text-muted)]">{f.detail}</p>
              {f.evidence.length > 0 && (
                <ul className="mt-2 list-disc space-y-0.5 pl-5 text-xs text-[var(--color-text-muted)]">
                  {f.evidence.map((e) => (
                    <li key={e}>{e}</li>
                  ))}
                </ul>
              )}
              {audience === "recruiter" && f.related.length > 0 && (
                <p className="mt-2 text-xs text-[var(--color-text-muted)]">
                  Related:{" "}
                  {f.related.map((r, i) => (
                    <span key={r.user_id}>
                      {i > 0 && ", "}
                      <Link to={`/candidates/${r.user_id}`} className="text-[var(--color-brand-400)] hover:underline">
                        {r.name}
                      </Link>
                    </span>
                  ))}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}

      {report.skipped.length > 0 && (
        <p className="mt-4 text-[11px] text-[var(--color-text-faint)]">{report.skipped.join(" ")}</p>
      )}
    </section>
  );
}