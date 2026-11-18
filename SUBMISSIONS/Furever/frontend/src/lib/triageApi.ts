/**
 * Triage conversation API client. PROJECT_ROADMAP.md Part 9.
 *
 * The conversation can run anonymously, or be grounded in a signed-in dog's context and
 * structured visible observations from a shared street-dog passport. The `mockVerification`
 * field remains only for deterministic development tests.
 *
 * Every call optionally carries the signed-in dog's bearer token (Task 2.5): when present,
 * the backend attaches the dog's profile/medical context and saves the completed assessment
 * to that dog's history. Without it the triage still runs (the demo path) but saves nothing.
 */

import { request } from "./api";

export type UrgencyLevel = "emergency_now" | "urgent_24h" | "soon_routine" | "monitor_at_home";

export type AgeGroup = "puppy" | "adult" | "senior" | "unknown";

export type MockVerificationKey =
  | "none"
  | "verified_labrador"
  | "provisional_beagle"
  | "uncertain_mixed";

export type SeverityTrend = "improving" | "stable" | "worsening" | "unknown";

export interface SymptomEpisode {
  onset?: string;
  duration?: string;
  severity_trend?: SeverityTrend;
}

export interface SymptomOption {
  symptom_id: string;
  label: string;
  lay_description: string;
}

export interface PendingQuestion {
  kind: "emergency_screen" | "single_symptom" | "open_text";
  prompt: string;
  options: SymptomOption[];
}

export interface PossibleExplanation {
  label: string;
  supporting_observations: string[];
  certainty: "possible";
}

export interface TriageResultPayload {
  urgency: UrgencyLevel;
  triggered_red_flags: string[];
  possible_explanations: PossibleExplanation[];
  recommended_next_steps: string[];
  what_to_monitor: string[];
  disclaimer: string;
  breed_context: string[];
}

export interface TriageState {
  session_id: string;
  urgency: UrgencyLevel;
  is_complete: boolean;
  pending_question: PendingQuestion | null;
  result: TriageResultPayload | null;
  registry_context: {
    dog_id: string;
    display_name: string;
    observations: {
      sign: string;
      present: boolean;
      confidence: number | null;
      quality_sufficient: boolean;
      location: string | null;
      urgency: string;
      verification_status: string;
      evidence_note: string | null;
    }[];
  } | null;
  context_kind: "anonymous" | "legacy_private" | "private_dog" | "registry" | "lost_alert" | "found_report";
  private_dog_id: string | null;
}

function authHeaders(token?: string): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export const triageApi = {
  createSession: (
    options: {
      ageGroup?: AgeGroup;
      isPregnantOrRecentlyWhelped?: boolean;
      mockVerification?: MockVerificationKey;
      registryDogId?: string;
      privateDogId?: string;
      lostCaseCode?: string;
      foundReportCode?: string;
    },
    token?: string,
  ) =>
    request<TriageState>("/triage/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(token) },
      body: JSON.stringify({
        age_group: options.ageGroup ?? "unknown",
        is_pregnant_or_recently_whelped: options.isPregnantOrRecentlyWhelped ?? false,
        mock_verification: options.mockVerification ?? "none",
        registry_dog_id: options.registryDogId,
        private_dog_id: options.privateDogId,
        lost_case_code: options.lostCaseCode,
        found_report_code: options.foundReportCode,
      }),
    }),

  submitScreen: (sessionId: string, presentSymptomIds: string[], note?: string, token?: string) =>
    request<TriageState>(`/triage/sessions/${sessionId}/screen`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(token) },
      body: JSON.stringify({
        present_symptom_ids: presentSymptomIds,
        note: note || undefined,
      }),
    }),

  submitOpenText: (
    sessionId: string,
    text?: string,
    episode?: SymptomEpisode,
    token?: string,
  ) =>
    request<TriageState>(`/triage/sessions/${sessionId}/describe`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(token) },
      body: JSON.stringify({
        text: text || undefined,
        onset: episode?.onset || undefined,
        duration: episode?.duration || undefined,
        severity_trend: episode?.severity_trend || undefined,
      }),
    }),

  submitAnswer: (
    sessionId: string,
    symptomId: string,
    present: boolean | null,
    freeText?: string,
    token?: string,
  ) =>
    request<TriageState>(`/triage/sessions/${sessionId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(token) },
      body: JSON.stringify({
        symptom_id: symptomId,
        present,
        free_text: freeText || undefined,
      }),
    }),

  getSession: (sessionId: string, token?: string) =>
    request<TriageState>(`/triage/sessions/${sessionId}`, {
      headers: authHeaders(token),
    }),
};
