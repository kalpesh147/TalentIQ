export interface Certificate {
  id: string;
  name: string;
  issuer: string | null;
  credential_url: string | null;
  issue_date: string | null;
  created_at: string;
}

export interface Hackathon {
  id: string;
  name: string;
  project_name: string | null;
  position: string | null;
  description: string | null;
  project_url: string | null;
  event_date: string | null;
  created_at: string;
}

export interface Profile {
  id: string;
  user_id: string;
  headline: string | null;
  bio: string | null;
  location: string | null;
  portfolio_url: string | null;
  resume_file_path: string | null;
  skills: string[];
  github_username: string | null;
  github_stats: Record<string, unknown>;
  github_synced_at: string | null;
  linkedin_text: string | null;
  created_at: string;
  updated_at: string;
  certificates: Certificate[];
  hackathons: Hackathon[];
}

export interface ProfileUpdatePayload {
  headline?: string;
  bio?: string;
  location?: string;
  portfolio_url?: string;
  github_username?: string;
  linkedin_text?: string;
}

// Payloads for adding entries. Dates must be "YYYY-MM-DD" or null,
// because the backend rejects empty strings for date fields.
export interface CertificateInput {
  name: string;
  issuer: string | null;
  credential_url: string | null;
  issue_date: string | null;
}

export interface HackathonInput {
  name: string;
  project_name: string | null;
  position: string | null;
  description: string | null;
  project_url: string | null;
  event_date: string | null;
}