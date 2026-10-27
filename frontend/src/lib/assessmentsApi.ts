/**
 * AI symptom assessment API client. Master prompt Task 2.5.
 *
 * Assessments are created by the triage flow, not by the owner, so this client is read-only:
 * list the dog's assessments and fetch one in detail. Every call carries the signed-in dog's
 * token; the backend scopes all assessment data to that dog.
 */

import { request } from "./api";

export interface AssessmentExplanation {
  label: string;
  supporting_observations: string[];
  certainty: "possible";
}

export interface Assessment {
  id: string;
  dog_id: string;
  urgency: string;
  triggered_red_flags: string[];
  present_symptoms: string[];
  possible_explanations: AssessmentExplanation[];
  recommended_next_steps: string[];
  what_to_monitor: string[];
  breed_context: string[];
  onset: string | null;
  duration: string | null;
  severity_trend: string | null;
  free_text_notes: string[];
  source: string;
  verification_status: string;
  created_at: string;
}

function authHeaders(token: string): Record<string, string> {
  return { Authorization: `Bearer ${token}` };
}

export const assessmentsApi = {
  list: (token: string) => request<Assessment[]>("/assessments", { headers: authHeaders(token) }),

  get: (token: string, assessmentId: string) =>
    request<Assessment>(`/assessments/${assessmentId}`, { headers: authHeaders(token) }),
};
