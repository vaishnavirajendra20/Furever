/**
 * Daily mood tracking API client.
 *
 * Every call carries the signed-in dog's token; the backend scopes all mood entries to
 * that dog, so a client never supplies a dog id.
 */

import { request } from "./api";

export type MoodKey = "happy" | "calm" | "normal" | "anxious" | "low_energy" | "uncomfortable";

export interface MoodEntry {
  id: string;
  dog_id: string;
  entry_date: string; // YYYY-MM-DD, the owner's local calendar day
  mood: MoodKey;
  note: string | null;
  created_at: string;
  updated_at: string;
}

export const MOOD_OPTIONS: { key: MoodKey; label: string }[] = [
  { key: "happy", label: "Happy / Playful" },
  { key: "calm", label: "Calm / Relaxed" },
  { key: "normal", label: "Normal" },
  { key: "anxious", label: "Anxious / Stressed" },
  { key: "low_energy", label: "Low Energy" },
  { key: "uncomfortable", label: "Uncomfortable" },
];

export function moodLabel(key: MoodKey): string {
  return MOOD_OPTIONS.find((option) => option.key === key)?.label ?? key;
}

/** The owner's local calendar day as YYYY-MM-DD, without timezone drift. */
export function localDateString(date: Date = new Date()): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

const bearer = (token: string): Record<string, string> => ({
  Authorization: `Bearer ${token}`,
});

export const moodsApi = {
  list: (token: string) => request<MoodEntry[]>("/moods", { headers: bearer(token) }),

  /** Upsert the entry for ``entryDate`` (one per dog per day). */
  save: (token: string, mood: MoodKey, note: string | null, entryDate: string) =>
    request<MoodEntry>("/moods/today", {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...bearer(token) },
      body: JSON.stringify({ mood, note, entry_date: entryDate }),
    }),
};
