import { useEffect, useRef, useState } from "react";
import { fetchMyProfile, syncGithub, updateMyProfile, uploadResume } from "../api/profile";
import type { Profile } from "../types/profile";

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
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Could not upload resume.");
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
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Could not sync GitHub.");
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

  const inputClass =
    "mt-1 w-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white/5 px-3 py-2 text-sm text-[var(--color-text)] outline-none placeholder:text-[var(--color-text-faint)] focus:border-[var(--color-brand-500)]";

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
            className="rounded-[var(--radius-md)] bg-[var(--color-brand-600)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-700)] disabled:opacity-60"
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
            className="rounded-[var(--radius-md)] bg-[var(--color-brand-600)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-700)] disabled:opacity-60"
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
            className="rounded-[var(--radius-md)] bg-[var(--color-brand-600)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-700)] disabled:opacity-60"
          >
            {savingLinkedin ? "Saving..." : "Save LinkedIn text"}
          </button>
          {linkedinSaved && (
            <span className="text-sm text-[var(--color-success)]">Saved</span>
          )}
        </div>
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