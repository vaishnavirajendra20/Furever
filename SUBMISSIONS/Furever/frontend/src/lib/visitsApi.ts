/**
 * Veterinary visit API client. Master prompt Task 2.3.
 *
 * Every call carries the signed-in dog's token; the backend scopes all visit data to that
 * dog, so a client never supplies a dog id.
 */

import { request } from "./api";

export interface Visit {
  id: string;
  dog_id: string;
  veterinarian_id: string | null;
  veterinarian_name: string | null;
  clinic_name: string | null;
  clinic_address: string | null;
  clinic_phone: string | null;
  clinic_email: string | null;
  veterinarian_registration_id: string | null;
  visit_date: string | null;
  reason_for_visit: string | null;
  symptoms_reported: string | null;
  diagnosis: string | null;
  examination_findings: string | null;
  tests_and_results: string | null;
  treatments_prescribed: string | null;
  medication_instructions: string | null;
  follow_up_recommendations: string | null;
  follow_up_appointment_date: string | null;
  source: string;
  verification_status: string;
  created_at: string;
  updated_at: string;
}

export interface VisitDocument {
  id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface VisitDetail extends Visit {
  documents: VisitDocument[];
}

export interface VisitInput {
  veterinarian_name: string | null;
  clinic_name: string | null;
  clinic_address: string | null;
  clinic_phone: string | null;
  clinic_email: string | null;
  veterinarian_registration_id: string | null;
  visit_date: string | null;
  reason_for_visit: string | null;
  symptoms_reported: string | null;
  diagnosis: string | null;
  examination_findings: string | null;
  tests_and_results: string | null;
  treatments_prescribed: string | null;
  medication_instructions: string | null;
  follow_up_recommendations: string | null;
  follow_up_appointment_date: string | null;
}

const bearer = (token: string): Record<string, string> => ({
  Authorization: `Bearer ${token}`,
});

export const visitsApi = {
  list: (token: string) => request<Visit[]>("/visits", { headers: bearer(token) }),

  get: (token: string, visitId: string) =>
    request<VisitDetail>(`/visits/${visitId}`, { headers: bearer(token) }),

  create: (token: string, input: VisitInput) =>
    request<Visit>("/visits", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(input),
    }),

  update: (token: string, visitId: string, input: VisitInput) =>
    request<Visit>(`/visits/${visitId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(input),
    }),

  /** Link (or re-link) a visit to a normalized veterinarian profile (Task 3.5 section B). */
  linkVeterinarian: (token: string, visitId: string, veterinarianId: string) =>
    request<Visit>(`/visits/${visitId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify({ veterinarian_id: veterinarianId }),
    }),

  uploadDocument: (token: string, visitId: string, file: File) => {
    const form = new FormData();
    form.append("file", file, file.name);
    return request<VisitDocument>(`/visits/${visitId}/documents`, {
      method: "POST",
      headers: bearer(token),
      body: form,
    });
  },
};

/**
 * Download a preserved document and hand it to the browser as a file. The endpoint requires
 * the auth token, so it cannot be a plain <a href>; it is fetched and turned into a blob.
 */
export async function downloadDocument(
  token: string,
  visitId: string,
  documentId: string,
  filename: string,
): Promise<void> {
  const response = await fetch(`/api/visits/${visitId}/documents/${documentId}`, {
    headers: bearer(token),
  });
  if (!response.ok) throw new Error("That document could not be downloaded.");

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
