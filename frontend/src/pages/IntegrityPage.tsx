import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchIntegrityList, type IntegrityListItem } from "../api/integrity";
import { priorityTone } from "../components/integrityTone";

export default function IntegrityPage() {
  const [items, setItems] = useState<IntegrityListItem[]>([]);
  const [onlyFlagged, setOnlyFlagged] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchIntegrityList()
      .then((r) => setItems(r.items))
      .catch(() => setError("Could not load integrity reviews."))
      .finally(() => setLoading(false));
  }, []);

  const shown = onlyFlagged ? items.filter((i) => i.flag_count > 0) : items;

  return (
    <div className="mx-auto max-w-4xl">
      <h1 className="text-2xl font-bold text-[var(--color-text)]">Integrity review</h1>
      <p className="mt-1 text-sm text-[var(--color-text-muted)]">
        Candidates ordered by how much their profile needs a human look. Rule-based checks only: nothing here is
        proof of dishonesty.
      </p>

      <label className="mt-5 flex items-center gap-2 text-sm text-[var(--color-text-muted)]">
        <input type="checkbox" checked={onlyFlagged} onChange={(e) => setOnlyFlagged(e.target.checked)} />
        Only candidates with flags
      </label>

      {error && <p className="mt-4 text-sm text-[var(--color-danger)]">{error}</p>}
      {loading && <p className="mt-6 text-sm text-[var(--color-text-muted)]">Checking profiles…</p>}
      {!loading && !error && shown.length === 0 && (
        <div className="glass-panel mt-6 rounded-[var(--radius-xl)] p-8 text-center text-sm text-[var(--color-text-muted)]">
          No flagged profiles.
        </div>
      )}

      <div className="mt-4 space-y-3">
        {shown.map((i) => (
          <Link
            key={i.user_id}
            to={`/candidates/${i.user_id}`}
            className="glass-panel flex items-center justify-between gap-4 rounded-[var(--radius-xl)] p-5 transition-colors hover:border-[var(--color-border-strong)]"
          >
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-[var(--color-text)]">{i.full_name}</p>
              <p className="truncate text-xs text-[var(--color-text-muted)]">{i.headline || "No headline yet"}</p>
              {i.top_flags.length > 0 && (
                <p className="mt-2 text-xs text-[var(--color-text-muted)]">{i.top_flags.join(" · ")}</p>
              )}
            </div>
            <span className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium ${priorityTone[i.priority]}`}>
              {i.priority === "None" ? "No flags" : i.priority}
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}