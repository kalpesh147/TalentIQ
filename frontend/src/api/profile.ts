import { apiClient } from "../lib/apiClient";
import type {
  Certificate,
  CertificateInput,
  Hackathon,
  HackathonInput,
  Profile,
  ProfileUpdatePayload,
} from "../types/profile";

export async function fetchMyProfile(): Promise<Profile> {
  const { data } = await apiClient.get<Profile>("/api/profile/me");
  return data;
}

export async function updateMyProfile(payload: ProfileUpdatePayload): Promise<Profile> {
  const { data } = await apiClient.patch<Profile>("/api/profile/me", payload);
  return data;
}

export async function uploadResume(file: File): Promise<Profile> {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await apiClient.post<Profile>("/api/profile/me/resume", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function syncGithub(): Promise<Profile> {
  const { data } = await apiClient.post<Profile>("/api/profile/me/github/sync");
  return data;
}

export async function addCertificate(payload: CertificateInput): Promise<Certificate> {
  const { data } = await apiClient.post<Certificate>("/api/profile/me/certificates", payload);
  return data;
}

export async function deleteCertificate(id: string): Promise<void> {
  await apiClient.delete(`/api/profile/me/certificates/${id}`);
}

export async function addHackathon(payload: HackathonInput): Promise<Hackathon> {
  const { data } = await apiClient.post<Hackathon>("/api/profile/me/hackathons", payload);
  return data;
}

export async function deleteHackathon(id: string): Promise<void> {
  await apiClient.delete(`/api/profile/me/hackathons/${id}`);
}