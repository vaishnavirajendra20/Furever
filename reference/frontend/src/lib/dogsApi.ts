/**
 * Dog account API client. Master prompt Task 2.1.
 *
 * Shares `request` from lib/api.ts so login/register errors surface the same
 * user-facing messages as the rest of the app.
 */

import { request } from "./api";

export interface DogProfile {
  id: string;
  login_id: string;
  name: string;
  breed: string | null;
  date_of_birth: string | null;
  sex: string | null;
  weight_kg: number | null;
  allergies: string | null;
  medical_conditions: string | null;
}

export interface AuthResponse {
  token: string;
  dog: DogProfile;
}

export interface RegisterInput {
  login_id: string;
  password: string;
  name: string;
  breed?: string;
  date_of_birth?: string;
  sex?: string;
  weight_kg?: number;
  allergies?: string;
  medical_conditions?: string;
}

export interface ProfileUpdate {
  name?: string;
  breed?: string | null;
  date_of_birth?: string | null;
  sex?: string | null;
  weight_kg?: number | null;
  allergies?: string | null;
  medical_conditions?: string | null;
}

const bearer = (token: string): Record<string, string> => ({
  Authorization: `Bearer ${token}`,
});

export const dogsApi = {
  register: (input: RegisterInput) =>
    request<AuthResponse>("/dogs/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    }),

  login: (loginId: string, password: string) =>
    request<AuthResponse>("/dogs/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ login_id: loginId, password }),
    }),

  me: (token: string) => request<DogProfile>("/dogs/me", { headers: bearer(token) }),

  update: (token: string, patch: ProfileUpdate) =>
    request<DogProfile>("/dogs/me", {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify(patch),
    }),
};
