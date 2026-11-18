/**
 * Structured extraction API client. Master prompt Task 3.3.
 *
 * Turns a scan's OCR text into editable structured fields (via the local LLM), then the
 * owner reviews/corrects/confirms them. Saving a confirmed extraction to History/Medication
 * is Task 3.4.
 */

import { request } from "./api";

export interface ExtractedMedication {
  name_as_written: string | null;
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
}

export interface ExtractionData {
  veterinarian_name: string | null;
  clinic_name: string | null;
  clinic_address: string | null;
  clinic_phone: string | null;
  clinic_email: string | null;
  veterinarian_registration_id: string | null;
  visit_date: string | null;
  document_type: string | null;
  patient_name: string | null;
  patient_breed: string | null;
  patient_age: string | null;
  reason_for_visit: string | null;
  symptoms_reported: string | null;
  diagnosis: string | null;
  differential_diagnoses: string[];
  examination_findings: string | null;
  tests_and_results: string[];
  treatments_prescribed: string | null;
  follow_up_recommendations: string | null;
  follow_up_appointment_date: string | null;
  medications: ExtractedMedication[];
  uncertain_fields: string[];
}

export interface Extraction {
  id: string;
  scan_id: string;
  dog_id: string;
  status: string;
  data: ExtractionData;
  mismatch_fields: string[];
  visit_id: string | null;
  created_at: string;
  updated_at: string;
}

const bearer = (token: string): Record<string, string> => ({
  Authorization: `Bearer ${token}`,
});

export const extractionsApi = {
  /** Run extraction on a scan's OCR text (returns the existing extraction if already run). */
  extract: (token: string, scanId: string) =>
    request<Extraction>(`/scans/${scanId}/extract`, {
      method: "POST",
      headers: bearer(token),
    }),

  get: (token: string, extractionId: string) =>
    request<Extraction>(`/extractions/${extractionId}`, { headers: bearer(token) }),

  /** Replace the extraction's data with the owner's corrected version. */
  update: (token: string, extractionId: string, data: ExtractionData) =>
    request<Extraction>(`/extractions/${extractionId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(data),
    }),

  confirm: (token: string, extractionId: string) =>
    request<Extraction>(`/extractions/${extractionId}/confirm`, {
      method: "POST",
      headers: bearer(token),
    }),

  cancel: (token: string, extractionId: string) =>
    request<void>(`/extractions/${extractionId}`, { method: "DELETE", headers: bearer(token) }),
};
