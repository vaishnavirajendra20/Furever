/**
 * Medication API client. Master prompt Task 2.4.
 *
 * Every call carries the signed-in dog's token; the backend scopes all medication data to
 * that dog, so a client never supplies a dog id. `source` / `verification_status` are not
 * part of the input shape: manual entry is always "manual_entry / verified" (the owner's own
 * account), and those values are set by the backend rather than chosen by the owner.
 */

import { request } from "./api";

export type MedicationStatus = "active" | "completed" | "discontinued" | "unconfirmed";

export interface Medication {
  id: string;
  dog_id: string;
  visit_id: string | null;
  source_document_id: string | null;
  prescribing_veterinarian: string | null;
  name: string;
  normalized_name: string | null;
  brand_name: string | null;
  strength: string | null;
  dosage_amount: string | null;
  dosage_unit: string | null;
  route: string | null;
  frequency: string | null;
  duration: string | null;
  start_date: string | null;
  end_date: string | null;
  instructions: string | null;
  warnings: string | null;
  status: MedicationStatus;
  source: string;
  verification_status: string;
  created_at: string;
  updated_at: string;
  needs_review: boolean;
}

export interface MedicationInput {
  visit_id: string | null;
  prescribing_veterinarian: string | null;
  name: string;
  brand_name: string | null;
  strength: string | null;
  dosage_amount: string | null;
  dosage_unit: string | null;
  route: string | null;
  frequency: string | null;
  duration: string | null;
  start_date: string | null;
  end_date: string | null;
  instructions: string | null;
  warnings: string | null;
  status: MedicationStatus;
}

const bearer = (token: string): Record<string, string> => ({
  Authorization: `Bearer ${token}`,
});

export const medicationsApi = {
  list: (token: string) => request<Medication[]>("/medications", { headers: bearer(token) }),

  get: (token: string, medicationId: string) =>
    request<Medication>(`/medications/${medicationId}`, { headers: bearer(token) }),

  create: (token: string, input: MedicationInput) =>
    request<Medication>("/medications", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(input),
    }),

  update: (token: string, medicationId: string, input: Partial<MedicationInput>) =>
    request<Medication>(`/medications/${medicationId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(input),
    }),
};
