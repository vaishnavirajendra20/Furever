/**
 * Document scan API client. Master prompt Task 3.2.
 *
 * Scans a photograph/selected image of a veterinary document, OCR'd locally by the backend.
 * Every call carries the signed-in dog's token; the backend scopes all scan data to that dog.
 */

import { request } from "./api";

export interface ScanPage {
  id: string;
  page_number: number;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  ocr_text: string | null;
  ocr_confidence: number | null;
  unreadable: boolean;
}

export interface ScanSummary {
  id: string;
  dog_id: string;
  page_count: number;
  status: string;
  created_at: string;
}

export interface Scan extends ScanSummary {
  pages: ScanPage[];
}

const bearer = (token: string): Record<string, string> => ({
  Authorization: `Bearer ${token}`,
});

export const scansApi = {
  /** Upload one or more page images and run OCR over them. Returns the scan with OCR text. */
  upload: (token: string, files: File[]) => {
    const form = new FormData();
    for (const file of files) {
      form.append("files", file, file.name);
    }
    return request<Scan>("/scans", {
      method: "POST",
      headers: bearer(token),
      body: form,
    });
  },

  list: (token: string) => request<ScanSummary[]>("/scans", { headers: bearer(token) }),

  get: (token: string, scanId: string) =>
    request<Scan>(`/scans/${scanId}`, { headers: bearer(token) }),
};

/**
 * Fetch a preserved page image as an object URL so it can be shown in an <img>. The endpoint
 * requires the auth token, so it cannot be a plain src URL.
 */
export async function pageImageUrl(
  token: string,
  scanId: string,
  pageId: string,
): Promise<string> {
  const response = await fetch(`/api/scans/${scanId}/pages/${pageId}`, {
    headers: bearer(token),
  });
  if (!response.ok) throw new Error("That page could not be loaded.");
  const blob = await response.blob();
  return URL.createObjectURL(blob);
}
