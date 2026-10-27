/**
 * Veterinarian profiles, owner ratings and treatment outcomes. Master prompt Task 3.5.
 *
 * Every call carries the signed-in dog's token. Reviews and outcomes are owner-scoped by the
 * backend; the client never supplies a dog id.
 */

import { request } from "./api";

export interface Veterinarian {
  id: string;
  full_name: string;
  clinic_name: string | null;
  clinic_address: string | null;
  phone: string | null;
  email: string | null;
  registration_id: string | null;
  identity_verification_status: string;
  clinic_verification_status: string;
  created_at: string;
  updated_at: string;
}

export interface VetReviewPublic {
  id: string;
  from_recorded_visit: boolean;
  overall_rating: number | null;
  communication_rating: number | null;
  professionalism_rating: number | null;
  clarity_rating: number | null;
  accessibility_rating: number | null;
  improvement_rating: number | null;
  written_review: string | null;
  created_at: string;
  updated_at: string;
}

export interface VetReview {
  id: string;
  veterinarian_id: string;
  dog_id: string;
  visit_id: string | null;
  overall_rating: number | null;
  communication_rating: number | null;
  professionalism_rating: number | null;
  clarity_rating: number | null;
  accessibility_rating: number | null;
  improvement_rating: number | null;
  written_review: string | null;
  created_at: string;
  updated_at: string;
}

export interface VetSummary {
  veterinarian_id: string;
  recorded_visit_count: number;
  outcome_report_count: number;
  review_count: number;
  improvement_percent: number | null;
  no_improvement_percent: number | null;
  average_overall_rating: number | null;
  period_from: string | null;
  period_to: string | null;
  average_days_to_outcome: number | null;
  recent_reviews: VetReviewPublic[];
}

export interface VetProfile extends Veterinarian {
  summary: VetSummary;
}

export interface VeterinarianInput {
  full_name: string;
  clinic_name?: string | null;
  clinic_address?: string | null;
  phone?: string | null;
  email?: string | null;
  registration_id?: string | null;
  identity_verification_status?: string;
  clinic_verification_status?: string;
}

export interface VetReviewInput {
  visit_id?: string | null;
  overall_rating?: number | null;
  communication_rating?: number | null;
  professionalism_rating?: number | null;
  clarity_rating?: number | null;
  accessibility_rating?: number | null;
  improvement_rating?: number | null;
  written_review?: string | null;
}

export type OutcomeType =
  | "improved"
  | "unchanged"
  | "worsened"
  | "returned"
  | "treatment_changed"
  | "follow_up_required"
  | "unknown";

export interface TreatmentOutcome {
  id: string;
  visit_id: string;
  dog_id: string;
  outcome: string;
  comments: string | null;
  reported_at: string | null;
  created_at: string;
}

export interface TreatmentOutcomeInput {
  outcome: OutcomeType;
  comments?: string | null;
  reported_at?: string | null;
}

const bearer = (token: string): Record<string, string> => ({
  Authorization: `Bearer ${token}`,
});

const json = (token: string): Record<string, string> => ({
  "Content-Type": "application/json",
  ...bearer(token),
});

export const veterinariansApi = {
  list: (token: string, query?: string) =>
    request<Veterinarian[]>(
      `/veterinarians${query ? `?q=${encodeURIComponent(query)}` : ""}`,
      { headers: bearer(token) },
    ),

  match: (
    token: string,
    params: { registration_id?: string; name?: string; clinic_name?: string },
  ) => {
    const search = new URLSearchParams();
    if (params.registration_id) search.set("registration_id", params.registration_id);
    if (params.name) search.set("name", params.name);
    if (params.clinic_name) search.set("clinic_name", params.clinic_name);
    return request<Veterinarian[]>(`/veterinarians/match?${search.toString()}`, {
      headers: bearer(token),
    });
  },

  get: (token: string, vetId: string) =>
    request<VetProfile>(`/veterinarians/${vetId}`, { headers: bearer(token) }),

  create: (token: string, input: VeterinarianInput) =>
    request<Veterinarian>("/veterinarians", {
      method: "POST",
      headers: json(token),
      body: JSON.stringify(input),
    }),

  update: (token: string, vetId: string, input: Partial<VeterinarianInput>) =>
    request<Veterinarian>(`/veterinarians/${vetId}`, {
      method: "PATCH",
      headers: json(token),
      body: JSON.stringify(input),
    }),

  createReview: (token: string, vetId: string, input: VetReviewInput) =>
    request<VetReview>(`/veterinarians/${vetId}/reviews`, {
      method: "POST",
      headers: json(token),
      body: JSON.stringify(input),
    }),

  updateReview: (token: string, vetId: string, reviewId: string, input: VetReviewInput) =>
    request<VetReview>(`/veterinarians/${vetId}/reviews/${reviewId}`, {
      method: "PATCH",
      headers: json(token),
      body: JSON.stringify(input),
    }),

  deleteReview: (token: string, vetId: string, reviewId: string) =>
    request<void>(`/veterinarians/${vetId}/reviews/${reviewId}`, {
      method: "DELETE",
      headers: bearer(token),
    }),
};

export const outcomesApi = {
  list: (token: string, visitId: string) =>
    request<TreatmentOutcome[]>(`/visits/${visitId}/outcomes`, { headers: bearer(token) }),

  create: (token: string, visitId: string, input: TreatmentOutcomeInput) =>
    request<TreatmentOutcome>(`/visits/${visitId}/outcomes`, {
      method: "POST",
      headers: json(token),
      body: JSON.stringify(input),
    }),

  update: (
    token: string,
    visitId: string,
    outcomeId: string,
    input: Partial<TreatmentOutcomeInput>,
  ) =>
    request<TreatmentOutcome>(`/visits/${visitId}/outcomes/${outcomeId}`, {
      method: "PATCH",
      headers: json(token),
      body: JSON.stringify(input),
    }),

  remove: (token: string, visitId: string, outcomeId: string) =>
    request<void>(`/visits/${visitId}/outcomes/${outcomeId}`, {
      method: "DELETE",
      headers: bearer(token),
    }),
};
