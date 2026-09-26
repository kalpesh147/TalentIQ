import { useAuthStore } from "../store/authStore";

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);

  return (
    <div className="min-h-screen bg-[var(--color-surface-muted)] p-8">
      <div className="mx-auto max-w-2xl rounded-[var(--radius-xl)] bg-[var(--color-surface)] p-6 shadow-sm border border-[var(--color-border)]">
        <h1 className="text-xl font-semibold text-[var(--color-text)]">
          Welcome, {user?.full_name}
        </h1>
        <p className="mt-1 text-sm text-[var(--color-text-muted)]">
          Logged in as {user?.email} ({user?.role})
        </p>
        <div className="mt-4 flex gap-3">
          <a
            href="/profile"
            className="rounded-[var(--radius-md)] bg-[var(--color-brand-600)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-700)]"
          >
            My Profile
          </a>
          <button
            onClick={logout}
            className="rounded-[var(--radius-md)] border border-[var(--color-border)] px-4 py-2 text-sm hover:bg-[var(--color-surface-muted)]"
          >
            Log out
          </button>
        </div>
      </div>
    </div>
  );
}