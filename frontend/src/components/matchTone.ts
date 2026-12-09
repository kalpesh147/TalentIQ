export function matchTone(p: number): string {
  if (p >= 70) return "text-[var(--color-success)] bg-[var(--color-success)]/10 border-[var(--color-success)]/30";
  if (p >= 45) return "text-[var(--color-brand-400)] bg-[var(--color-brand-500)]/10 border-[var(--color-brand-500)]/30";
  return "text-[var(--color-warning)] bg-[var(--color-warning)]/10 border-[var(--color-warning)]/30";
}