import { request } from "./api";

export interface OwnerProfile {
  id: string;
  login_id: string;
  display_name: string | null;
}

export interface PrivateDogProfile {
  id: string;
  name: string;
  breed: string | null;
  date_of_birth: string | null;
  sex: string | null;
  weight_kg: number | null;
  allergies: string | null;
  medical_conditions: string | null;
  archived_at: string | null;
  sharing_mode: "private" | "shared_with_members";
}

export interface PrivateTimelineEntry { id: string; kind: string; occurred_at: string; title: string; summary: string; source: string; verification_status: string; visibility: string; author_role?: string; author_name?: string | null; photo_id?: string; photo_url?: string; }
export interface PrivateMoodEntry { id: string; private_dog_id: string; entry_at: string; time_precision?: "date" | "datetime"; mood: string; note: string | null; source: string; verification_status: string; created_at: string; }
export interface PrivateTimelinePage { entries: PrivateTimelineEntry[]; has_more: boolean; next_offset: number; }
export interface PrivateMoodPage { entries: PrivateMoodEntry[]; has_more: boolean; next_offset: number; }
export interface PrivateVeterinarianGrant { id: string; login_id: string; full_name: string; granted_at: string; }
export interface PrivateVeterinaryRecord { id: string; private_dog_id: string; record_type: "owner_visit_summary" | "veterinary_report"; visit_at: string; original_text: string; treatment: string | null; follow_up: string | null; source: string; verification_status: string; author_role: string; author_name: string | null; created_at: string; }
export interface PrivatePhotoIdentityCheck { state: "no_reference" | "consistent" | "needs_confirmation" | "abstained"; score: number | null; reference_photo_id: string | null; checked_at?: string | null; user_confirmed?: boolean; message: string }
export interface PrivatePhoto { id: string; created_at: string; url: string; is_primary: boolean; analysis: { state: string; analysis_id: string | null; ai_breed: string | null; ai_decision: string | null; owner_confirmed_breed: string | null; owner_confirmed_at: string | null; packet: Record<string, unknown> | null }; identity_check: PrivatePhotoIdentityCheck }
export interface PrivatePassport { dog: PrivateDogProfile; permissions: { is_owner: boolean }; visibility: { mode: string; public: boolean; description: string }; photos: PrivatePhoto[]; care_events: { id: string; event_type: string; summary: string; event_at: string | null; source: string; verification_status: string; visibility: string }[]; reminders: { id: string; title: string; due_at: string; completed_at: string | null }[]; timeline: PrivateTimelineEntry[]; timeline_has_more: boolean; }
export interface LostDogCase { id: string; public_code: string; status: string; public_name: string | null; public_markings: string; general_area: string; contact_method: string; photo_ids: string[]; expires_at: string | null; created_at: string; updated_at: string; }

export interface OwnerAuthResponse {
  token: string;
  owner: OwnerProfile;
  private_dogs: PrivateDogProfile[];
}

export interface PrivateDogInput {
  name: string;
  breed?: string;
  date_of_birth?: string;
  sex?: string;
  weight_kg?: number;
  allergies?: string;
  medical_conditions?: string;
  sharing_mode?: "private" | "shared_with_members";
}

const bearer = (token: string): Record<string, string> => ({ Authorization: `Bearer ${token}` });

export const ownersApi = {
  register: (login_id: string, password: string, display_name?: string) =>
    request<OwnerAuthResponse>("/owners/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ login_id, password, display_name }),
    }),
  login: (login_id: string, password: string) =>
    request<OwnerAuthResponse>("/owners/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ login_id, password }),
    }),
  listDogs: (token: string) => request<PrivateDogProfile[]>("/owners/private-dogs", { headers: bearer(token) }),
  createDog: (token: string, input: PrivateDogInput) =>
    request<PrivateDogProfile>("/owners/private-dogs", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(input),
    }),
  updateDog: (token: string, dogId: string, input: Partial<PrivateDogInput>) =>
    request<PrivateDogProfile>(`/owners/private-dogs/${dogId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(input),
    }),
  archiveDog: (token: string, dogId: string) =>
    request<PrivateDogProfile>(`/owners/private-dogs/${dogId}`, {
      method: "DELETE",
      headers: bearer(token),
    }),
  checkPhotoIdentity: (token: string, dogId: string, file: Blob, filename: string) => {
    const body = new FormData();
    body.append("file", file, filename);
    return request<PrivatePhotoIdentityCheck>(`/owners/private-dogs/${dogId}/photos/check`, { method: "POST", headers: bearer(token), body });
  },
  uploadPhoto: (token: string, dogId: string, file: Blob, filename: string, identityConfirmed = false) => {
    const body = new FormData();
    body.append("file", file, filename);
    body.append("identity_confirmed", String(identityConfirmed));
    return request<PrivatePhoto>(`/owners/private-dogs/${dogId}/photos`, {
      method: "POST",
      headers: bearer(token),
      body,
    });
  },
  setPrimaryPhoto: (token: string, dogId: string, photoId: string) => request<PrivatePhoto>(`/owners/private-dogs/${dogId}/photos/${photoId}/primary`, { method: "POST", headers: bearer(token) }),
  savePhotoAnalysis: (token: string, dogId: string, photoId: string, input: { analysis_id: string; state: string; packet: Record<string, unknown> | null }) => request<PrivatePhoto>(`/owners/private-dogs/${dogId}/photos/${photoId}/analysis`, { method: "PATCH", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
  confirmPhotoBreed: (token: string, dogId: string, photoId: string, breed: string | null) => request<PrivatePhoto>(`/owners/private-dogs/${dogId}/photos/${photoId}/breed`, { method: "PATCH", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify({ breed }) }),
  passport: (token: string, dogId: string) => request<PrivatePassport>(`/owners/private-dogs/${dogId}/passport`, { headers: bearer(token) }),
  timeline: (token: string, dogId: string, offset: number) => request<PrivateTimelinePage>(`/owners/private-dogs/${dogId}/timeline?offset=${offset}&limit=50`, { headers: bearer(token) }),
  moods: (token: string, dogId: string, offset = 0) => request<PrivateMoodPage>(`/owners/private-dogs/${dogId}/moods?offset=${offset}&limit=100`, { headers: bearer(token) }),
  addMood: (token: string, dogId: string, input: { entry_at: string; mood: string; note?: string | null }) => request<PrivateMoodEntry>(`/owners/private-dogs/${dogId}/moods`, { method: "POST", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
  veterinarianGrants: (token: string, dogId: string) => request<PrivateVeterinarianGrant[]>(`/owners/private-dogs/${dogId}/veterinarians`, { headers: bearer(token) }),
  grantVeterinarian: (token: string, dogId: string, login_id: string) => request<PrivateVeterinarianGrant>(`/owners/private-dogs/${dogId}/veterinarians`, { method: "POST", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify({ login_id }) }),
  revokeVeterinarian: (token: string, dogId: string, grantId: string) => request<void>(`/owners/private-dogs/${dogId}/veterinarians/${grantId}`, { method: "DELETE", headers: bearer(token) }),
  veterinaryRecords: (token: string, dogId: string) => request<PrivateVeterinaryRecord[]>(`/owners/private-dogs/${dogId}/veterinary-records`, { headers: bearer(token) }),
  ownerVisitCompleted: (token: string, dogId: string, input: { visit_at: string; original_text: string; treatment?: string; follow_up?: string }) => request<PrivateVeterinaryRecord>(`/owners/private-dogs/${dogId}/veterinary-records`, { method: "POST", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
  addCareEvent: (token: string, dogId: string, input: { event_type: string; summary: string; event_at?: string }) => request(`/owners/private-dogs/${dogId}/care-events`, { method: "POST", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
  addReminder: (token: string, dogId: string, input: { title: string; due_at: string }) => request(`/owners/private-dogs/${dogId}/reminders`, { method: "POST", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
  completeReminder: (token: string, dogId: string, reminderId: string, completed: boolean) => request(`/owners/private-dogs/${dogId}/reminders/${reminderId}`, { method: "PATCH", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify({ completed }) }),
  lostCases: (token: string, dogId: string) => request<LostDogCase[]>(`/owners/private-dogs/${dogId}/lost-cases`, { headers: bearer(token) }),
  createLostCase: (token: string, dogId: string, input: { public_name?: string; public_markings: string; general_area: string; contact_method: string; expires_at?: string }) => request<LostDogCase>(`/owners/private-dogs/${dogId}/lost-cases`, { method: "POST", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
  updateLostCase: (token: string, caseId: string, input: { status?: string }) => request<LostDogCase>(`/owners/lost-cases/${caseId}`, { method: "PATCH", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
};
