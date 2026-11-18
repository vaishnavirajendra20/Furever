/**
 * Drives one triage conversation: setup -> emergency screen -> history-taking -> result.
 *
 * Mirrors useAnalysis.ts's phase-based shape, but there is no background job or SSE
 * stream here - each turn is a single request/response, so `busy` is the only progress
 * signal a caller needs.
 *
 * Accepts an optional auth token (Task 2.5): when the signed-in dog's token is present it is
 * sent on every call, so the backend can attach the dog's profile context and save the
 * completed assessment to that dog's history.
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError } from "../lib/api";
import {
  triageApi,
  type AgeGroup,
  type MockVerificationKey,
  type SymptomEpisode,
  type TriageState,
} from "../lib/triageApi";

export type TriagePhase = "setup" | "screen" | "describe" | "conversation" | "complete" | "error";

function phaseFor(state: TriageState): TriagePhase {
  if (state.is_complete) return "complete";
  if (state.pending_question?.kind === "emergency_screen") return "screen";
  if (state.pending_question?.kind === "open_text") return "describe";
  return "conversation";
}

export function useTriage(token?: string | null) {
  const [phase, setPhase] = useState<TriagePhase>("setup");
  const [state, setState] = useState<TriageState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(false);
  const generation = useRef(0);

  useEffect(() => () => { generation.current += 1; }, []);

  const run = useCallback(async (action: () => Promise<TriageState>) => {
    if (inFlight.current) return;
    inFlight.current = true;
    const requestGeneration = generation.current;
    setBusy(true);
    setError(null);
    try {
      const next = await action();
      if (requestGeneration !== generation.current) return;
      setState(next);
      setPhase(phaseFor(next));
    } catch (err) {
      if (requestGeneration !== generation.current) return;
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      if (requestGeneration === generation.current) {
        inFlight.current = false;
        setBusy(false);
      }
    }
  }, []);

  const start = useCallback(
    (options: {
      ageGroup?: AgeGroup;
      isPregnantOrRecentlyWhelped?: boolean;
      mockVerification?: MockVerificationKey;
      registryDogId?: string;
      privateDogId?: string;
      lostCaseCode?: string;
      foundReportCode?: string;
    }) => run(() => triageApi.createSession(options, token ?? undefined)),
    [run, token],
  );

  const submitScreen = useCallback(
    (presentSymptomIds: string[], note?: string) => {
      if (!state) return Promise.resolve();
      return run(() =>
        triageApi.submitScreen(state.session_id, presentSymptomIds, note, token ?? undefined),
      );
    },
    [run, state, token],
  );

  const submitOpenText = useCallback(
    (text?: string, episode?: SymptomEpisode) => {
      if (!state) return Promise.resolve();
      return run(() =>
        triageApi.submitOpenText(state.session_id, text, episode, token ?? undefined),
      );
    },
    [run, state, token],
  );

  const submitAnswer = useCallback(
    (symptomId: string, present: boolean | null, freeText?: string) => {
      if (!state) return Promise.resolve();
      return run(() =>
        triageApi.submitAnswer(state.session_id, symptomId, present, freeText, token ?? undefined),
      );
    },
    [run, state, token],
  );

  const reset = useCallback(() => {
    generation.current += 1;
    inFlight.current = false;
    setBusy(false);
    setState(null);
    setError(null);
    setPhase("setup");
  }, []);

  return { phase, state, error, busy, start, submitScreen, submitOpenText, submitAnswer, reset };
}
