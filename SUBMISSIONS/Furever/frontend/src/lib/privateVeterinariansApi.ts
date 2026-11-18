import { request } from "./api";

export interface VeterinarianSession { token: string; login_id: string; full_name: string; identity_verification_status: string; }
export interface GrantedPet { id: string; name: string; granted_at: string; }
export interface VeterinarianRecord { id: string; record_type: string; visit_at: string; original_text: string; treatment: string | null; follow_up: string | null; source: string; verification_status: string; author_role: string; author_name: string | null; }
export interface VeterinarianAssistantCheck { id: string; created_at: string; urgency: string; triggered_red_flags: string[]; present_symptoms: string[]; possible_explanations: { label: string }[]; recommended_next_steps: string[]; what_to_monitor: string[]; source: string; verification_status: string; }

const bearer = (token: string) => ({ Authorization: `Bearer ${token}` });

export const privateVeterinariansApi = {
  register: (input: { login_id: string; password: string; full_name: string; clinic_name?: string; registration_id?: string }) => request<VeterinarianSession>("/private-veterinarians/register", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(input) }),
  login: (input: { login_id: string; password: string }) => request<VeterinarianSession>("/private-veterinarians/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(input) }),
  pets: (token: string) => request<GrantedPet[]>("/private-veterinarians/me/pets", { headers: bearer(token) }),
  records: (token: string, petId: string) => request<VeterinarianRecord[]>(`/private-veterinarians/me/pets/${petId}/records`, { headers: bearer(token) }),
  assistantHistory: (token: string, petId: string) => request<VeterinarianAssistantCheck[]>(`/private-veterinarians/me/pets/${petId}/assistant-history`, { headers: bearer(token) }),
  addReport: (token: string, petId: string, input: { visit_at: string; original_text: string; treatment?: string; follow_up?: string }) => request<VeterinarianRecord>(`/private-veterinarians/me/pets/${petId}/reports`, { method: "POST", headers: { "Content-Type": "application/json", ...bearer(token) }, body: JSON.stringify(input) }),
};
