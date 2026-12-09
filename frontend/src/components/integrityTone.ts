import type { Priority } from "../api/integrity";

// Kept out of IntegrityPanel.tsx so that file only exports a component
// (required for React fast refresh).
export const priorityTone: Record<Priority, string> = {
  High: "bg-[var(--color-danger)]/15 text-[var(--color-danger)]",
  Medium: "bg-[var(--color-warning)]/15 text-[var(--color-warning)]",
  Low: "bg-[var(--color-brand-500)]/15 text-[var(--color-brand-400)]",
  None: "bg-[var(--color-success)]/15 text-[var(--color-success)]",
};