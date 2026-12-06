import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import {
  createJob,
  fetchJob,
  updateJob,
  type ExperienceLevel,
  type JobInput,
} from "../api/jobs";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function errorMessage(err: any, fallback: string): string {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  return fallback;
}

const splitSkills = (s: string) =>
  s
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);

const inputClass =
  "w-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-3 py-2 text-sm text-[var(--color-text)] outline-none focus:border-[var(--color-brand-500)]";
const labelClass = "mb-1 block text-xs font-medium text-[var(--color-text-muted)]";

export default function JobFormPage() {
  const { id } = useParams();
  const editing = Boolean(id);
  const navigate = useNavigate();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [required, setRequired] = useState("");
  const [nice, setNice] = useState("");
  const [level, setLevel] = useState<ExperienceLevel | "">("");
  const [location, setLocation] = useState("");
  const [status, setStatus] = useState<"open" | "closed">("open");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [warning, setWarning] = useState<string[]>([]);

  useEffect(() => {
    if (!id) return;
    fetchJob(id)
      .then((j) => {
        setTitle(j.title);
        setDescription(j.description);
        setRequired(j.required_skills.join(", "));
        setNice(j.nice_to_have_skills.join(", "));
        setLevel(j.experience_level ?? "");
        setLocation(j.location ?? "");
        setStatus(j.status);
      })
      .catch(() => setError("Could not load this job."));
  }, [id]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError("");
    setWarning([]);
    const body: JobInput = {
      title,
      description,
      required_skills: splitSkills(required),
      nice_to_have_skills: splitSkills(nice),
      experience_level: level || null,
      location: location.trim() || null,
    };
    try {
      const saved = editing && id ? await updateJob(id, { ...body, status }) : await createJob(body);
      if (saved.unrecognized_skills.length > 0) {
        // Stay on the page so the recruiter sees which skills were dropped.
        setWarning(saved.unrecognized_skills);
        if (!editing) navigate(`/jobs/${saved.id}/edit`, { replace: true });
      } else {
        navigate(`/jobs/${saved.id}`);
      }
    } catch (err) {
      setError(errorMessage(err, "Could not save the job."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl">
      <Link
        to={editing && id ? `/jobs/${id}` : "/jobs"}
        className="inline-flex items-center gap-1 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
      >
        <ArrowLeft size={14} /> Back
      </Link>
      <h1 className="mt-3 text-2xl font-bold text-[var(--color-text)]">
        {editing ? "Edit job" : "New job"}
      </h1>

      <form onSubmit={handleSubmit} className="glass-panel mt-6 space-y-4 rounded-[var(--radius-xl)] p-6">
        <div>
          <label className={labelClass}>Title</label>
          <input className={inputClass} value={title} onChange={(e) => setTitle(e.target.value)} required minLength={3} />
        </div>
        <div>
          <label className={labelClass}>Description (min 20 characters)</label>
          <textarea className={inputClass} rows={6} value={description} onChange={(e) => setDescription(e.target.value)} required minLength={20} />
        </div>
        <div>
          <label className={labelClass}>Required skills (comma separated)</label>
          <input className={inputClass} value={required} onChange={(e) => setRequired(e.target.value)} placeholder="python, fastapi, postgresql" />
        </div>
        <div>
          <label className={labelClass}>Nice-to-have skills</label>
          <input className={inputClass} value={nice} onChange={(e) => setNice(e.target.value)} placeholder="docker, aws" />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className={labelClass}>Experience level</label>
            <select className={inputClass} value={level} onChange={(e) => setLevel(e.target.value as ExperienceLevel | "")}>
              <option value="">Any</option>
              <option value="intern">Intern</option>
              <option value="entry">Entry</option>
              <option value="mid">Mid</option>
              <option value="senior">Senior</option>
            </select>
          </div>
          <div>
            <label className={labelClass}>Location</label>
            <input className={inputClass} value={location} onChange={(e) => setLocation(e.target.value)} />
          </div>
        </div>
        {editing && (
          <div>
            <label className={labelClass}>Status</label>
            <select className={inputClass} value={status} onChange={(e) => setStatus(e.target.value as "open" | "closed")}>
              <option value="open">Open</option>
              <option value="closed">Closed</option>
            </select>
          </div>
        )}

        {warning.length > 0 && (
          <div className="rounded-[var(--radius-md)] border border-[var(--color-warning)]/30 bg-[var(--color-warning)]/10 p-3 text-sm text-[var(--color-warning)]">
            Saved, but these skills weren't recognised and are ignored in matching:{" "}
            <strong>{warning.join(", ")}</strong>. Check the spelling.{" "}
            <Link to={id ? `/jobs/${id}` : "/jobs"} className="underline">
              Continue to job
            </Link>
          </div>
        )}
        {error && <p className="text-sm text-[var(--color-danger)]">{error}</p>}

        <button
          type="submit"
          disabled={saving}
          className="rounded-[var(--radius-md)] bg-[var(--color-brand-500)] px-5 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-600)] disabled:opacity-50"
        >
          {saving ? "Saving…" : editing ? "Save changes" : "Create job"}
        </button>
      </form>
    </div>
  );
}