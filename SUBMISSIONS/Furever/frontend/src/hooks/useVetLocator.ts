/**
 * Drives the "find nearby vets" flow: consent-gated geolocation, a manual address
 * fallback, and the resulting clinic list. PROJECT_ROADMAP.md Part 10, task 9.
 */

import { useCallback, useState } from "react";

import { ApiError } from "../lib/api";
import { vetApi, type Clinic } from "../lib/vetApi";

export type VetLocatorPhase = "idle" | "locating" | "searching" | "results" | "error";

/**
 * Rounded to roughly 100 m before it ever leaves the browser - the same privacy
 * requirement the backend applies again independently (roadmap task 8; belt and braces,
 * since a client-side rounding step is trivially bypassed by anyone motivated to).
 */
function roundCoordinate(value: number): number {
  return Math.round(value * 1000) / 1000;
}

export function useVetLocator() {
  const [phase, setPhase] = useState<VetLocatorPhase>("idle");
  const [clinics, setClinics] = useState<Clinic[]>([]);
  const [searchedRadiusKm, setSearchedRadiusKm] = useState<number | null>(null);
  const [attribution, setAttribution] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const searchAt = useCallback(async (lat: number, lon: number, emergencyOnly: boolean) => {
    setPhase("searching");
    setError(null);
    try {
      const result = await vetApi.findClinics(
        roundCoordinate(lat),
        roundCoordinate(lon),
        emergencyOnly,
      );
      setClinics(result.clinics);
      setSearchedRadiusKm(result.searched_radius_km);
      setAttribution(result.attribution);
      setPhase("results");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not search for nearby vets.");
      setPhase("error");
    }
  }, []);

  /** Only ever called from a click - geolocation is never requested silently. */
  const locateMe = useCallback(
    (emergencyOnly: boolean) => {
      if (!("geolocation" in navigator)) {
        setError("Location isn't available in this browser. Try entering an address instead.");
        setPhase("error");
        return;
      }
      setPhase("locating");
      setError(null);
      navigator.geolocation.getCurrentPosition(
        (position) => {
          void searchAt(position.coords.latitude, position.coords.longitude, emergencyOnly);
        },
        () => {
          setError(
            "Location access was denied or unavailable. Try entering an address instead.",
          );
          setPhase("error");
        },
        { timeout: 10000 },
      );
    },
    [searchAt],
  );

  const searchByAddress = useCallback(
    async (query: string, emergencyOnly: boolean) => {
      setPhase("locating");
      setError(null);
      try {
        const geocoded = await vetApi.geocode(query);
        await searchAt(geocoded.lat, geocoded.lon, emergencyOnly);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "That location could not be found.");
        setPhase("error");
      }
    },
    [searchAt],
  );

  const reset = useCallback(() => {
    setPhase("idle");
    setClinics([]);
    setSearchedRadiusKm(null);
    setAttribution(null);
    setError(null);
  }, []);

  return {
    phase,
    clinics,
    searchedRadiusKm,
    attribution,
    error,
    locateMe,
    searchByAddress,
    reset,
  };
}
