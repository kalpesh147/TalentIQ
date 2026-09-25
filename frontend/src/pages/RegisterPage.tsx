import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { registerUser } from "../api/auth";
import { useAuthStore } from "../store/authStore";
import type { RegisterPayload } from "../types/auth";

export default function RegisterPage() {
  const navigate = useNavigate();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [form, setForm] = useState<RegisterPayload>({
    email: "",
    password: "",
    full_name: "",
    role: "candidate",
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function update<K extends keyof RegisterPayload>(key: K, value: RegisterPayload[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { access_token, user } = await registerUser(form);
      setAuth(user, access_token);
      navigate("/dashboard");
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Could not create account.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--color-surface-muted)] px-4">
      <div className="w-full max-w-sm rounded-[var(--radius-xl)] bg-[var(--color-surface)] p-8 shadow-sm border border-[var(--color-border)]">
        <h1 className="text-2xl font-semibold text-[var(--color-text)]">Create your account</h1>
        <p className="mt-1 text-sm text-[var(--color-text-muted)]">
          Join TalentIQ as a candidate or recruiter
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-[var(--color-text)]">
              Full name
            </label>
            <input
              required
              value={form.full_name}
              onChange={(e) => update("full_name", e.target.value)}
              className="mt-1 w-full rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 text-sm outline-none focus:border-[var(--color-brand-500)]"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[var(--color-text)]">
              Email
            </label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => update("email", e.target.value)}
              className="mt-1 w-full rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 text-sm outline-none focus:border-[var(--color-brand-500)]"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[var(--color-text)]">
              Password
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => update("password", e.target.value)}
              className="mt-1 w-full rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 text-sm outline-none focus:border-[var(--color-brand-500)]"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[var(--color-text)]">
              I am a
            </label>
            <select
              value={form.role}
              onChange={(e) => update("role", e.target.value as RegisterPayload["role"])}
              className="mt-1 w-full rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 text-sm outline-none focus:border-[var(--color-brand-500)]"
            >
              <option value="candidate">Candidate</option>
              <option value="recruiter">Recruiter</option>
            </select>
          </div>

          {error && <p className="text-sm text-[var(--color-danger)]">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-[var(--radius-md)] bg-[var(--color-brand-600)] py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-700)] disabled:opacity-60"
          >
            {loading ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className="mt-4 text-center text-sm text-[var(--color-text-muted)]">
          Already have an account?{" "}
          <Link to="/login" className="text-[var(--color-brand-600)] hover:underline">
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}