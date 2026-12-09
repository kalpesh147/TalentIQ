import { useEffect, useRef, useState } from "react";
import {
  addCertificate,
  addHackathon,
  deleteCertificate,
  deleteHackathon,
  fetchMyProfile,
  syncGithub,
  updateMyProfile,
  uploadResume,
} from "../api/profile";
import type { Profile } from "../types/profile";

// Empty form fields must become null, or the backend rejects them (especially dates).
function orNull(value: string): string | null {
  const trimmed = value.trim();
  return trimmed === "" ? null : trimmed;
}

// Only render links that are real web URLs, never "javascript:" or similar.
function safeUrl(url: string | null): string | null {
  return url && /^https?:\/\//i.test(url) ? url : null;
}

function formatDate(value: string | null): string | null {
  if (!value) return null;
  return new Date(value).toLocaleDateString("en-IN", {
    year: "numeric",
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

function errorMessage(err: unknown, fallback: string): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  return fallback;
}

const emptyCertForm = { name: "", issuer: "", credential_url: "", issue_date: "" };
const emptyHackForm = {
  name: "",
  project_name: "",
  position: "",
  project_url: "",
  event_date: "",
  description: "",
};

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [headline, setHeadline] = useState("");
  const [savingHeadline, setSavingHeadline] = useState(false);
  const [githubUsername, setGithubUsername] = useState("");
  const [syncingGithub, setSyncingGithub] = useState(false);
  const [linkedinText, setLinkedinText] = useState("");
  const [savingLinkedin, setSavingLinkedin] = useState(false);
  const [linkedinSaved, setLinkedinSaved] = useState(false);
  const [certForm, setCertForm] = useState(emptyCertForm);
  const [savingCert, setSavingCert] = useState(false);
  const [hackForm, setHackForm] = useState(emptyHackForm);
  const [savingHack, setSavingHack] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetchMyProfile()
      .then((p) => {
        setProfile(p);
        setHeadline(p.headline ?? "");
        setGithubUsername(p.github_username ?? "");
        setLinkedinText(p.linkedin_text ?? "");
      })
      .catch(() => setError("Could not load your profile."))
      .finally(() => setLoading(false));
  }, []);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.type !== "application/pdf") {
      setError("Please upload a PDF file.");
      return;
    }

    setError(null);
    setUploading(true);
    try {
      const updated = await uploadResume(file);
      setProfile(updated);
    } catch (err) {
      setError(errorMessage(err, "Could not upload resume."));
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleSaveHeadline() {
    setSavingHeadline(true);
    try {
      const updated = await updateMyProfile({ headline });
      setProfile(updated);
    } catch {
      setError("Could not save headline.");
    } finally {
      setSavingHeadline(false);
    }
  }

  async function handleSaveGithubUsername() {
    setError(null);
    try {
      const updated = await updateMyProfile({ github_username: githubUsername });
      setProfile(updated);
    } catch {
      setError("Could not save GitHub username.");
    }
  }

  async function handleSyncGithub() {
    setError(null);
    setSyncingGithub(true);
    try {
      const updated = await syncGithub();
      setProfile(updated);
    } catch (err) {
      setError(errorMessage(err, "Could not sync GitHub."));
    } finally {
      setSyncingGithub(false);
    }
  }

  async function handleSaveLinkedin() {
    setError(null);
    setSavingLinkedin(true);
    setLinkedinSaved(false);
    try {
      const updated = await updateMyProfile({ linkedin_text: linkedinText });
      setProfile(updated);
      setLinkedinSaved(true);
    } catch {
      setError("Could not save LinkedIn text.");
    } finally {
      setSavingLinkedin(false);
    }
  }

  async function handleAddCertificate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (certForm.name.trim().length < 2) {
      setError("Certificate name must be at least 2 characters.");
      return;
    }
    setSavingCert(true);
    try {
      const created = await addCertificate({
        name: certForm.name.trim(),
        issuer: orNull(certForm.issuer),
        credential_url: orNull(certForm.credential_url),
        issue_date: orNull(certForm.issue_date),
      });
      setProfile((prev) =>
        prev ? { ...prev, certificates: [...prev.certificates, created] } : prev
      );
      setCertForm(emptyCertForm);
    } catch (err) {
      setError(errorMessage(err, "Could not add certificate."));
    } finally {
      setSavingCert(false);
    }
  }

  async function handleDeleteCertificate(id: string) {
    setError(null);
    try {
      await deleteCertificate(id);
      setProfile((prev) =>
        prev ? { ...prev, certificates: prev.certificates.filter((c) => c.id !== id) } : prev
      );
    } catch (err) {
      setError(errorMessage(err, "Could not delete certificate."));
    }
  }

  async function handleAddHackathon(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (hackForm.name.trim().length < 2) {
      setError("Hackathon name must be at least 2 characters.");
      return;
    }
    setSavingHack(true);
    try {
      const created = await addHackathon({
        name: hackForm.name.trim(),
        project_name: orNull(hackForm.project_name),
        position: orNull(hackForm.position),
        description: orNull(hackForm.description),
        project_url: orNull(hackForm.project_url),
        event_date: orNull(hackForm.event_date),
      });
      setProfile((prev) =>
        prev ? { ...prev, hackathons: [...prev.hackathons, created] } : prev
      );
      setHackForm(emptyHackForm);
    } catch (err) {
      setError(errorMessage(err, "Could not add hackathon."));
    } finally {
      setSavingHack(false);
    }
  }

  async function handleDeleteHackathon(id: string) {
    setError(null);
    try {
      await deleteHackathon(id);
      setProfile((prev) =>
        prev ? { ...prev, hackathons: prev.hackathons.filter((h) => h.id !== id) } : prev
      );
    } catch (err) {
      setError(errorMessage(err, "Could not delete hackathon."));
    }
  }

  const inputClass =
    "mt-1 w-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-3 py-2 text-sm text-[var(--color-text)] outline-none placeholder:text-[var(--color-text-faint)] focus:border-[var(--color-brand-500)]";

  const primaryButtonClass =
    "rounded-[var(--radius-md)] bg-[var(--color-brand-600)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-700)] disabled:opacity-60";

  const deleteButtonClass =
    "shrink-0 rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-1 text-xs text-[var(--color-danger)] hover:bg-white/5";

  const linkClass = "text-[var(--color-brand-400)] hover:underline";

  if (loading) {
    return <div className="text-[var(--color-text-muted)]">Loading profile...</div>;
  }

  const githubStats = profile?.github_stats as
    | { public_repos?: number; total_stars?: number; account_age_days?: number }
    | undefined;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="text-2xl font-semibold text-[var(--color-text)]">Your Profile</h1>

      {error && (
        <p className="rounded-[var(--radius-md)] border border-[var(--color-danger)]/30 bg-[var(--color-danger)]/10 px-4 py-2 text-sm text-[var(--color-danger)]">
          {error}
        </p>
      )}

      <div className="glass-panel rounded-[var(--radius-xl)] p-6">
        <label className="block text-sm font-medium text-[var(--color-text)]">Headline</label>
        <div className="mt-2 flex gap-2">
          <input
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            placeholder="e.g. Full-stack developer, AI/ML enthusiast"
            className={`flex-1 ${inputClass}`}
          />
          <button
            onClick={handleSaveHeadline}
            disabled={savingHeadline}
            className={primaryButtonClass}
          >
            {savingHeadline ? "Saving..." : "Save"}
          </button>
        </div>
      </div>

      <div className="glass-panel rounded-[var(--radius-xl)] p-6">
        <h2 className="text-sm font-medium text-[var(--color-text)]">Resume</h2>

        {profile?.resume_file_path ? (
          <p className="mt-1 text-sm text-[var(--color-success)]">
            Resume uploaded. {profile.skills.length} skills detected.
          </p>
        ) : (
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            No resume uploaded yet.
          </p>
        )}

        <input
          ref={fileInputRef}
          type="file"
          accept="application/pdf"
          onChange={handleFileChange}
          className="mt-3 block w-full text-sm text-[var(--color-text-muted)] file:mr-4 file:rounded-[var(--radius-md)] file:border-0 file:bg-[var(--color-brand-500)]/15 file:px-4 file:py-2 file:text-sm file:font-medium file:text-[var(--color-brand-400)] hover:file:bg-[var(--color-brand-500)]/25"
        />
        {uploading && (
          <p className="mt-2 text-sm text-[var(--color-text-muted)]">Uploading and parsing...</p>
        )}
      </div>

      <div className="glass-panel rounded-[var(--radius-xl)] p-6">
        <h2 className="text-sm font-medium text-[var(--color-text)]">GitHub</h2>

        <div className="mt-2 flex gap-2">
          <input
            value={githubUsername}
            onChange={(e) => setGithubUsername(e.target.value)}
            placeholder="your-github-username"
            className={`flex-1 ${inputClass}`}
          />
          <button
            onClick={handleSaveGithubUsername}
            className="rounded-[var(--radius-md)] border border-[var(--color-border)] px-4 py-2 text-sm text-[var(--color-text)] hover:bg-white/5"
          >
            Save
          </button>
          <button
            onClick={handleSyncGithub}
            disabled={syncingGithub || !profile?.github_username}
            className={primaryButtonClass}
          >
            {syncingGithub ? "Syncing..." : "Sync GitHub"}
          </button>
        </div>

        {profile?.github_synced_at && githubStats && (
          <div className="mt-4 grid grid-cols-3 gap-4 text-center">
            <div>
              <p className="text-lg font-semibold text-[var(--color-text)]">
                {githubStats.public_repos ?? 0}
              </p>
              <p className="text-xs text-[var(--color-text-muted)]">Public repos</p>
            </div>
            <div>
              <p className="text-lg font-semibold text-[var(--color-text)]">
                {githubStats.total_stars ?? 0}
              </p>
              <p className="text-xs text-[var(--color-text-muted)]">Total stars</p>
            </div>
            <div>
              <p className="text-lg font-semibold text-[var(--color-text)]">
                {githubStats.account_age_days ?? 0}
              </p>
              <p className="text-xs text-[var(--color-text-muted)]">Account age (days)</p>
            </div>
          </div>
        )}
      </div>

      <div className="glass-panel rounded-[var(--radius-xl)] p-6">
        <h2 className="text-sm font-medium text-[var(--color-text)]">LinkedIn</h2>
        <p className="mt-1 text-xs text-[var(--color-text-muted)]">
          LinkedIn has no public API, so paste your profile text here (About,
          Experience, Skills). Open your LinkedIn profile, select the sections,
          copy, and paste.
        </p>
        <textarea
          value={linkedinText}
          onChange={(e) => {
            setLinkedinText(e.target.value);
            setLinkedinSaved(false);
          }}
          rows={6}
          placeholder="Paste your LinkedIn profile text here..."
          className={`${inputClass} resize-y`}
        />
        <div className="mt-3 flex items-center gap-3">
          <button
            onClick={handleSaveLinkedin}
            disabled={savingLinkedin}
            className={primaryButtonClass}
          >
            {savingLinkedin ? "Saving..." : "Save LinkedIn text"}
          </button>
          {linkedinSaved && (
            <span className="text-sm text-[var(--color-success)]">Saved</span>
          )}
        </div>
      </div>

      <div className="glass-panel rounded-[var(--radius-xl)] p-6">
        <h2 className="text-sm font-medium text-[var(--color-text)]">Certificates</h2>

        {profile && profile.certificates.length > 0 ? (
          <ul className="mt-3 space-y-2">
            {profile.certificates.map((cert) => {
              const url = safeUrl(cert.credential_url);
              const date = formatDate(cert.issue_date);
              return (
                <li
                  key={cert.id}
                  className="flex items-start justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-3 py-2"
                >
                  <div className="min-w-0 text-sm">
                    <p className="font-medium text-[var(--color-text)]">{cert.name}</p>
                    <p className="text-xs text-[var(--color-text-muted)]">
                      {[cert.issuer, date].filter(Boolean).join(" · ") || "No details added"}
                    </p>
                    {url && (
                      <a
                        href={url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={`text-xs ${linkClass}`}
                      >
                        View credential
                      </a>
                    )}
                  </div>
                  <button
                    onClick={() => handleDeleteCertificate(cert.id)}
                    className={deleteButtonClass}
                  >
                    Delete
                  </button>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            No certificates added yet.
          </p>
        )}

        <form onSubmit={handleAddCertificate} className="mt-4 grid gap-3 sm:grid-cols-2">
          <input
            value={certForm.name}
            onChange={(e) => setCertForm({ ...certForm, name: e.target.value })}
            placeholder="Certificate name *"
            maxLength={200}
            className={inputClass}
          />
          <input
            value={certForm.issuer}
            onChange={(e) => setCertForm({ ...certForm, issuer: e.target.value })}
            placeholder="Issuer (e.g. Coursera)"
            maxLength={200}
            className={inputClass}
          />
          <input
            value={certForm.credential_url}
            onChange={(e) => setCertForm({ ...certForm, credential_url: e.target.value })}
            placeholder="Credential URL (https://...)"
            maxLength={500}
            className={inputClass}
          />
          <input
            type="date"
            value={certForm.issue_date}
            onChange={(e) => setCertForm({ ...certForm, issue_date: e.target.value })}
            className={inputClass}
          />
          <div className="sm:col-span-2">
            <button type="submit" disabled={savingCert} className={primaryButtonClass}>
              {savingCert ? "Adding..." : "Add certificate"}
            </button>
          </div>
        </form>
      </div>

      <div className="glass-panel rounded-[var(--radius-xl)] p-6">
        <h2 className="text-sm font-medium text-[var(--color-text)]">Hackathons</h2>

        {profile && profile.hackathons.length > 0 ? (
          <ul className="mt-3 space-y-2">
            {profile.hackathons.map((hack) => {
              const url = safeUrl(hack.project_url);
              const date = formatDate(hack.event_date);
              return (
                <li
                  key={hack.id}
                  className="flex items-start justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-3 py-2"
                >
                  <div className="min-w-0 text-sm">
                    <p className="font-medium text-[var(--color-text)]">{hack.name}</p>
                    <p className="text-xs text-[var(--color-text-muted)]">
                      {[hack.project_name, hack.position, date].filter(Boolean).join(" · ") ||
                        "No details added"}
                    </p>
                    {hack.description && (
                      <p className="mt-1 text-xs text-[var(--color-text-muted)]">
                        {hack.description}
                      </p>
                    )}
                    {url && (
                      <a
                        href={url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={`text-xs ${linkClass}`}
                      >
                        View project
                      </a>
                    )}
                  </div>
                  <button
                    onClick={() => handleDeleteHackathon(hack.id)}
                    className={deleteButtonClass}
                  >
                    Delete
                  </button>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            No hackathons added yet.
          </p>
        )}

        <form onSubmit={handleAddHackathon} className="mt-4 grid gap-3 sm:grid-cols-2">
          <input
            value={hackForm.name}
            onChange={(e) => setHackForm({ ...hackForm, name: e.target.value })}
            placeholder="Hackathon name *"
            maxLength={200}
            className={inputClass}
          />
          <input
            value={hackForm.project_name}
            onChange={(e) => setHackForm({ ...hackForm, project_name: e.target.value })}
            placeholder="Project name"
            maxLength={200}
            className={inputClass}
          />
          <input
            value={hackForm.position}
            onChange={(e) => setHackForm({ ...hackForm, position: e.target.value })}
            placeholder="Position (e.g. Winner, Finalist)"
            maxLength={100}
            className={inputClass}
          />
          <input
            type="date"
            value={hackForm.event_date}
            onChange={(e) => setHackForm({ ...hackForm, event_date: e.target.value })}
            className={inputClass}
          />
          <input
            value={hackForm.project_url}
            onChange={(e) => setHackForm({ ...hackForm, project_url: e.target.value })}
            placeholder="Project URL (https://...)"
            maxLength={500}
            className={`${inputClass} sm:col-span-2`}
          />
          <textarea
            value={hackForm.description}
            onChange={(e) => setHackForm({ ...hackForm, description: e.target.value })}
            rows={3}
            placeholder="What did you build?"
            className={`${inputClass} resize-y sm:col-span-2`}
          />
          <div className="sm:col-span-2">
            <button type="submit" disabled={savingHack} className={primaryButtonClass}>
              {savingHack ? "Adding..." : "Add hackathon"}
            </button>
          </div>
        </form>
      </div>

      {profile && profile.skills.length > 0 && (
        <div className="glass-panel rounded-[var(--radius-xl)] p-6">
          <h2 className="text-sm font-medium text-[var(--color-text)]">Detected Skills</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {profile.skills.map((skill) => (
              <span
                key={skill}
                className="rounded-full bg-[var(--color-brand-500)]/15 px-3 py-1 text-xs font-medium text-[var(--color-brand-400)]"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}