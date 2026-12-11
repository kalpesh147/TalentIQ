import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  UserCircle,
  Users,
  Briefcase,
  BadgeCheck,
  FileText,
  BarChart3,
  ShieldAlert,
  LogOut,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useAuthStore } from "../store/authStore";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  activePrefix?: string;
}

const candidateNav: NavItem[] = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/profile", label: "My Profile", icon: UserCircle },
  { to: "/my-jobs", label: "Job Matches", icon: Briefcase, activePrefix: "/my-jobs" },
  { to: "/my-applications", label: "My Applications", icon: FileText },
  { to: "/verify", label: "Verify Skills", icon: BadgeCheck },
];

const recruiterNav: NavItem[] = [
  { to: "/dashboard", label: "Candidates", icon: Users, activePrefix: "/candidates" },
  { to: "/jobs", label: "Jobs", icon: Briefcase, activePrefix: "/jobs" },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/integrity", label: "Integrity", icon: ShieldAlert },
];

const candidateSoon: { label: string; icon: LucideIcon }[] = [];

const recruiterSoon = [{ label: "Team Analytics", icon: Users }];

export default function DashboardLayout() {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const navigate = useNavigate();
  const location = useLocation();

  const isCandidate = user?.role === "candidate";
  const navItems = isCandidate ? candidateNav : recruiterNav;
  const comingSoon = isCandidate ? candidateSoon : recruiterSoon;

  function handleLogout() {
    logout();
    navigate("/login");
  }

  const initials = user?.full_name
    ?.split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <div className="flex min-h-screen bg-[var(--color-bg)]">
      <aside className="flex w-64 shrink-0 flex-col border-r border-[var(--color-border)] bg-[var(--color-surface)]">
        <div className="px-6 py-6">
          <NavLink to="/" className="text-lg font-bold tracking-tight text-[var(--color-text)]">
            Talent<span className="text-[var(--color-brand-400)]">IQ</span>
          </NavLink>
        </div>

        <nav className="flex-1 space-y-1 px-3">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => {
                const active =
                  isActive ||
                  (item.activePrefix !== undefined &&
                    location.pathname.startsWith(item.activePrefix));
                return `flex items-center gap-3 rounded-[var(--radius-md)] px-3 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-[var(--color-brand-500)]/15 text-[var(--color-brand-400)]"
                    : "text-[var(--color-text-muted)] hover:bg-white/5 hover:text-[var(--color-text)]"
                }`;
              }}
            >
              <item.icon size={18} />
              {item.label}
            </NavLink>
          ))}

          {comingSoon.length > 0 && (
            <p className="px-3 pb-1 pt-5 text-xs font-semibold uppercase tracking-wide text-[var(--color-text-faint)]">
              Coming soon
            </p>
          )}
          {comingSoon.map((item) => (
            <div
              key={item.label}
              className="flex cursor-not-allowed items-center gap-3 rounded-[var(--radius-md)] px-3 py-2 text-sm font-medium text-[var(--color-text-faint)]"
            >
              <item.icon size={18} />
              {item.label}
            </div>
          ))}
        </nav>

        <div className="border-t border-[var(--color-border)] p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[var(--color-brand-500)]/20 text-sm font-semibold text-[var(--color-brand-400)]">
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-[var(--color-text)]">
                {user?.full_name}
              </p>
              <p className="truncate text-xs capitalize text-[var(--color-text-muted)]">
                {user?.role}
              </p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="mt-3 flex w-full items-center gap-2 rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 text-sm text-[var(--color-text-muted)] hover:bg-white/5 hover:text-[var(--color-text)]"
          >
            <LogOut size={16} />
            Log out
          </button>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto p-8">
        <Outlet />
      </main>
    </div>
  );
}