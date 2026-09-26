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
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetchMyProfile()
      .then((p) => {
        setProfile(p);
        setHeadline(p.headline ?? "");
        setGithubUsername(p.github_username ?? "");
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

  if (loading) {
    return <div className="p-8 text-[var(--color-text-muted)]">Loading profile...</div>;
  }

  const githubStats = profile?.github_stats as
    | { public_repos?: number; total_stars?: number; account_age_days?: number }
    | undefined;

  return (
    <div className="min-h-screen bg-[var(--color-surface-muted)] p-8">
      <div className="mx-auto max-w-2xl space-y-6">
        <h1 className="text-xl font-semibold text-[var(--color-text)]">Your Profile</h1>

        {error && (
          <p className="rounded-[var(--radius-md)] bg-red-50 px-4 py-2 text-sm text-[var(--color-danger)]">
            {error}
          </p>
        )}

        <div className="rounded-[var(--radius-xl)] bg-[var(--color-surface)] p-6 shadow-sm border border-[var(--color-border)]">
          <label className="block text-sm font-medium text-[var(--color-text)]">
            Headline
          </label>
          <div className="mt-2 flex gap-2">
            <input
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
              placeholder="e.g. Full-stack developer, AI/ML enthusiast"
              className="flex-1 rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 text-sm outline-none focus:border-[var(--color-brand-500)]"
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

        <div className="rounded-[var(--radius-xl)] bg-[var(--color-surface)] p-6 shadow-sm border border-[var(--color-border)]">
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
            className="mt-3 block w-full text-sm text-[var(--color-text-muted)] file:mr-4 file:rounded-[var(--radius-md)] file:border-0 file:bg-[var(--color-brand-50)] file:px-4 file:py-2 file:text-sm file:font-medium file:text-[var(--color-brand-700)] hover:file:bg-[var(--color-brand-100)]"
          />
          {uploading && (
            <p className="mt-2 text-sm text-[var(--color-text-muted)]">Uploading and parsing...</p>
          )}
        </div>

        <div className="rounded-[var(--radius-xl)] bg-[var(--color-surface)] p-6 shadow-sm border border-[var(--color-border)]">
          <h2 className="text-sm font-medium text-[var(--color-text)]">GitHub</h2>

          <div className="mt-2 flex gap-2">
            <input
              value={githubUsername}
              onChange={(e) => setGithubUsername(e.target.value)}
              placeholder="your-github-username"
              className="flex-1 rounded-[var(--radius-md)] border border-[var(--color-border)] px-3 py-2 text-sm outline-none focus:border-[var(--color-brand-500)]"
            />
            <button
              onClick={handleSaveGithubUsername}
              className="rounded-[var(--radius-md)] border border-[var(--color-border)] px-4 py-2 text-sm hover:bg-[var(--color-surface-muted)]"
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

        {profile && profile.skills.length > 0 && (
          <div className="rounded-[var(--radius-xl)] bg-[var(--color-surface)] p-6 shadow-sm border border-[var(--color-border)]">
            <h2 className="text-sm font-medium text-[var(--color-text)]">
              Detected Skills
            </h2>
            <div className="mt-3 flex flex-wrap gap-2">
              {profile.skills.map((skill) => (
                <span
                  key={skill}
                  className="rounded-full bg-[var(--color-brand-50)] px-3 py-1 text-xs font-medium text-[var(--color-brand-700)]"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}