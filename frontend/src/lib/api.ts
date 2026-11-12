/**
 * Backend API client.
 *
 * Requests go to /api, which Vite proxies to FastAPI in development (see vite.config.ts).
 * That keeps the frontend free of absolute URLs so the same build works behind a reverse
 * proxy later.
 */

import type { EvidencePacket } from "../types/evidence";

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  environment: string;
  evidence_schema_version: string;
  database: { ok: boolean; error?: string };
  compute: {
    torch_installed: boolean;
    cuda_available: boolean;
    device: string;
    device_name?: string;
    total_vram_mb?: number;
    torch_version?: string;
    cuda_version?: string;
  };
  ollama: {
    ok: boolean;
    url: string;
    model: string;
    models?: string[];
    model_pulled?: boolean;
    error?: string;
  };
}

export interface PipelineStage {
  name: string;
  label: string;
}

/** Mirrors JobState in the backend. */
export type AnalysisState = "running" | "complete" | "rejected" | "failed";

export interface AnalysisResult {
  analysis_id: string;
  state: AnalysisState;
  message: string | null;
  rejection_code: "not_a_dog" | "multiple_dogs" | "subject_too_small" | "needs_better_photo" | null;
  packet: EvidencePacket | null;
}

export interface ProgressUpdate {
  stage: string;
  label: string;
  state: "pending" | "running" | "done" | "skipped" | "failed";
  detail?: string | null;
}

export interface RegistrySearchResult {
  id: string;
  public_code: string;
  display_name: string | null;
  distinguishing_marks: string | null;
  aliases: string[];
  status: string;
}

export interface RegistryProfile {
  dog: {
    id: string;
    public_code: string;
    display_name: string | null;
    breed_guess: string | null;
    sex: string | null;
    estimated_age: string | null;
    sterilization_status: string;
    vaccination_status: string;
    distinguishing_marks: string | null;
    status: string;
  };
  aliases: { alias: string; neighborhood: string | null; source: string }[];
  photos: {
    id: string;
    sighting_id: string | null;
    verification_status: string;
    source: string;
    created_at: string;
    url: string;
  }[];
  sightings: {
    id: string;
    observed_at: string;
    location_label: string | null;
    location_precision: string;
    notes: string | null;
    source: string;
    verification_status: string;
  }[];
  care_events: {
    id: string;
    event_type: string;
    summary: string;
    event_at: string | null;
    source: string;
    verification_status: string;
  }[];
  veterinary_history: {
    id: string;
    visit_date: string | null;
    clinic_name: string | null;
    diagnosis: string | null;
    verification_status: string;
    source: string;
  }[];
  ai_observations: {
    id: string;
    urgency: string;
    created_at: string;
    source: string;
    verification_status: string;
  }[];
  health_observations: RegistryHealthObservation[];
  timeline: {
    kind: "sighting" | "health_observation" | "care_event" | "veterinary_visit" | "assistant_check";
    occurred_at: string;
    title: string;
    summary: string;
    source: string;
    verification_status: string;
    issue_status?: string;
    photo_url: string | null;
  }[];
  medications: { id: string; name: string; status: string; source: string; verification_status: string }[];
}

export interface RegistryHealthObservation {
  id: string;
  dog_id: string;
  photo_id: string;
  sighting_id: string;
  sign: string;
  present: boolean;
  confidence: number | null;
  quality_sufficient: boolean;
  location: string | null;
  extent: string;
  evidence_note: string | null;
  possible_explanations: string[];
  urgency: string;
  model_version: string | null;
  source: string;
  verification_status: string;
  issue_status: string;
  escalation_state: string;
  observed_at: string;
  created_at: string;
  evidence_photo_url: string;
  comparison?: {
    previous_observed_at: string;
    previous_present: boolean;
    confidence_delta: number | null;
    state: "unchanged" | "changed";
    previous_evidence_photo_url: string;
  } | null;
}

export interface RegistryCareSummary {
  dog: { id: string; public_code: string; display_name: string };
  urgency: string;
  escalation: {
    urgency: string;
    label: string;
    priority: string;
    heading: string;
    message: string;
    action: string;
    show_vet_locator: boolean;
    show_rescue_guidance: boolean;
  };
  observations: {
    sign: string;
    present: boolean;
    urgency: string;
    confidence: number | null;
    extent: string;
    verification_status: string;
    observed_at: string;
  }[];
  last_reported_area: { label: string; precision: string } | null;
  shareable_text: string;
  disclaimer: string;
}

const BASE = "/api";

/**
 * An error carrying a message meant for the user.
 *
 * The backend returns specific, actionable text for every rejection, so the frontend's
 * job is to display it rather than to invent its own wording.
 */
export class ApiError extends Error {
  status?: number;
  code?: string;

  constructor(message: string, status?: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

const UNREACHABLE =
  "Furever is taking longer than expected to respond. Please try again in a moment.";

const SERVER_ERROR =
  "Furever encountered a server error. Please try again.";

const BAD_REQUEST =
  "That photo could not be sent for analysis. Please choose it again.";

/**
 * Turn any error response into a sentence a person can act on.
 *
 * UI_SPEC.md section 7 forbids generic copy, and "Request to /analysis failed" was
 * exactly that: it told the user nothing and it told them nothing *specific*. It reached
 * the screen whenever the body was not the shape this function now handles - most often
 * a 502 from the Vite dev proxy with an empty body, which means the backend is not
 * running. That is a completely diagnosable situation and the user should be told it.
 *
 * The backend sends `{detail: {code, message}}` for every failure it authors. Everything
 * else - FastAPI's own list-shaped validation errors, a bare string detail, a proxy error
 * page, an empty body - is somebody else's shape and gets copy chosen from the status.
 */
function describeFailure(status: number, body: unknown, path: string): { message: string; code?: string } {
  const detail = (body as { detail?: unknown } | null)?.detail;

  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const shaped = detail as { message?: unknown; code?: unknown };
    if (typeof shaped.message === "string" && shaped.message.length > 0) {
      return {
        message: shaped.message,
        code: typeof shaped.code === "string" ? shaped.code : undefined,
      };
    }
  }

  // 502/503/504 through the dev proxy, or a gateway in front of a deployment, all mean
  // the same thing: the application is up, the backend behind it is not.
  if (status === 502 || status === 503 || status === 504) {
    return { message: UNREACHABLE, code: "backend_unavailable" };
  }
  if (status >= 500) return { message: SERVER_ERROR, code: "server_error" };
  if (status === 404) {
    return {
      message: path.startsWith("/analysis")
        ? "That analysis no longer exists. Uploads are deleted automatically."
        : "That page or record could not be found.",
      code: "not_found",
    };
  }
  return { message: BAD_REQUEST, code: "bad_request" };
}

/** Exported so other API modules (e.g. lib/triageApi.ts) share the same error handling. */
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const method = (init?.method ?? "GET").toUpperCase();
  const retryable = method === "GET" || method === "HEAD";
  let response: Response | undefined;
  for (let attempt = 0; attempt < (retryable ? 2 : 1); attempt += 1) {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), retryable ? 10000 : 15000);
    try {
      response = await fetch(`${BASE}${path}`, { ...init, signal: controller.signal });
    } catch {
      window.clearTimeout(timeout);
      if (attempt === 0 && retryable) {
        await new Promise((resolve) => window.setTimeout(resolve, 250));
        continue;
      }
      // "The server is not running" is by far the most common failure in development,
      // and a generic network error would send someone hunting in the wrong place.
      const offline = typeof navigator !== "undefined" && !navigator.onLine;
      throw new ApiError(
        offline ? "You appear to be offline. Reconnect and try again." : UNREACHABLE,
        undefined,
        offline ? "offline" : "backend_unavailable",
      );
    }
    window.clearTimeout(timeout);
    if (!(retryable && (response.status === 502 || response.status === 503 || response.status === 504) && attempt === 0)) {
      break;
    }
    await new Promise((resolve) => window.setTimeout(resolve, 250));
  }

  if (!response) throw new ApiError(UNREACHABLE, undefined, "backend_unavailable");

  if (!response.ok) {
    let body: unknown = null;
    try {
      body = await response.json();
    } catch {
      // Not JSON - a proxy error page, or an empty body. describeFailure handles it.
    }
    const { message, code } = describeFailure(response.status, body, path);
    throw new ApiError(message, response.status, code);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  health: () => request<HealthResponse>("/health"),

  stages: () => request<PipelineStage[]>("/pipeline/stages"),

  /** Upload a photo and start the analysis. Returns the analysis id. */
  async upload(file: Blob, filename: string): Promise<string> {
    const form = new FormData();
    form.append("file", file, filename);
    const body = await request<{ analysis_id: string }>("/analysis", {
      method: "POST",
      body: form,
    });
    return body.analysis_id;
  },

  result: (analysisId: string) => request<AnalysisResult>(`/analysis/${analysisId}`),

  remove: (analysisId: string) => request<void>(`/analysis/${analysisId}`, { method: "DELETE" }),

  /**
   * The analysed photo with the detection box and mask drawn on it.
   *
   * A URL rather than a fetch: the browser can load it straight into an <img>, and the
   * response is marked no-store so it never outlives the session in a cache.
   */
  overlayUrl: (analysisId: string) => `${BASE}/analysis/${analysisId}/overlay`,

  /** Re-run the analysis about a different dog in the same photo. */
  chooseSubject: (analysisId: string, subjectIndex: number) =>
    request<AnalysisResult>(`/analysis/${analysisId}/subject`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subject_index: subjectIndex }),
    }),

  registrySearch: (query: string) =>
    request<{ results: RegistrySearchResult[] }>(`/registry/dogs?query=${encodeURIComponent(query)}`),

  registryProfile: (dogId: string) => request<RegistryProfile>(`/registry/dogs/${dogId}`),

  registryCareSummary: (dogId: string) =>
    request<RegistryCareSummary>(`/registry/dogs/${dogId}/care-summary`),

  followRegistryDog: (dogId: string, notificationsEnabled = true) =>
    request<{ tracking_token: string; public_code: string; notifications_enabled: boolean }>(`/registry/dogs/${dogId}/follow`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notifications_enabled: notificationsEnabled }),
    }),

  getRegistryFollow: (trackingToken: string) =>
    request<{ dog_id: string; public_code: string; display_name: string | null; notifications_enabled: boolean; revoked: boolean }>(
      `/registry/follows/${encodeURIComponent(trackingToken)}`,
    ),

  updateRegistryFollow: (trackingToken: string, notificationsEnabled: boolean) =>
    request<{ dog_id: string; notifications_enabled: boolean }>(`/registry/follows/${encodeURIComponent(trackingToken)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notifications_enabled: notificationsEnabled }),
    }),

  revokeRegistryFollow: (trackingToken: string) =>
    request<{ revoked: boolean; message: string }>(`/registry/follows/${encodeURIComponent(trackingToken)}`, {
      method: "DELETE",
    }),

  reviewRegistryHealthObservation: (
    observationId: string,
    action: "confirm" | "dispute" | "resolve" | "escalate_vet" | "escalate_rescue",
    token: string,
  ) =>
    request<{ observation: RegistryHealthObservation; review_id: string }>(
      `/registry/health-observations/${observationId}/review`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ action, reviewer_role: "contributor" }),
      },
    ),
};

/**
 * Subscribe to pipeline progress.
 *
 * Returns an unsubscribe function. The stream ends with a `complete` event, so the caller
 * never has to guess when to fetch the result.
 */
export function subscribeToProgress(
  analysisId: string,
  onProgress: (update: ProgressUpdate) => void,
  onComplete: (state: AnalysisState) => void,
  onError: () => void,
): () => void {
  const source = new EventSource(`${BASE}/analysis/${analysisId}/progress`);

  source.addEventListener("progress", (event) => {
    try {
      onProgress(JSON.parse((event as MessageEvent).data) as ProgressUpdate);
    } catch {
      // A malformed event should not tear down the stream.
    }
  });

  source.addEventListener("complete", (event) => {
    let state: AnalysisState = "complete";
    try {
      state = (JSON.parse((event as MessageEvent).data).state ?? "complete") as AnalysisState;
    } catch {
      // Fall back to the default.
    }
    source.close();
    onComplete(state);
  });

  source.onerror = () => {
    source.close();
    onError();
  };

  return () => source.close();
}
