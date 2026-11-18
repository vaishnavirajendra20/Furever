/**
 * Vet location API client. PROJECT_ROADMAP.md Part 10.
 */

import { request } from "./api";

export interface GeocodeResult {
  lat: number;
  lon: number;
  display_name: string;
}

export interface Clinic {
  id: string;
  name: string;
  address: string | null;
  lat: number;
  lon: number;
  distance_km: number;
  is_emergency: boolean;
  open_now: boolean | null;
  opening_hours_text: string | null;
  phone: string | null;
  website: string | null;
  directions_url: string;
}

export interface ClinicSearchResult {
  clinics: Clinic[];
  searched_radius_km: number;
  attribution: string;
}

export const vetApi = {
  geocode: (query: string) =>
    request<GeocodeResult>("/vet/geocode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    }),

  /**
   * POST, not a GET with `?lat=&lon=` - coordinates never sit in a URL beyond the one
   * Overpass call that needs them (mirrors the backend's own reasoning in app/api/vet.py).
   */
  findClinics: (lat: number, lon: number, emergencyOnly = false) =>
    request<ClinicSearchResult>("/vet/clinics", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lat, lon, emergency_only: emergencyOnly }),
    }),
};
