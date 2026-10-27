import { useCallback, useEffect, useState } from "react";

import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";
import { outcomesApi, type OutcomeType, type TreatmentOutcome } from "../lib/veterinariansApi";

const OUTCOME_LABELS: Record<OutcomeType, string> = {
  improved: "Symptoms improved",
  unchanged: "Symptoms remained unchanged",
  worsened: "Symptoms worsened",
  returned: "Symptoms returned",
  treatment_changed: "Treatment was changed by the veterinarian",
  follow_up_required: "A follow-up visit was required",
  unknown: "The outcome is unknown",
};

/**
 * Owner-reported treatment outcomes for one visit (Task 3.5 section D). Each report is
 * linked to this visit, not to the vet's whole career, and several reports at different
 * follow-up times are allowed.
 */
export function TreatmentOutcomeSection({ visitId }: { visitId: string }) {
  const { token } = useAuth();
  const [outcomes, setOutcomes] = useState<TreatmentOutcome[]>([]);
  const [outcome, setOutcome] = useState<OutcomeType>("improved");
  const [comments, setComments] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      setOutcomes(await outcomesApi.list(token, visitId));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Outcomes could not be loaded.");
    }
  }, [token, visitId]);

  useEffect(() => {
    void load();
  }, [load]);

  const submit = async () => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      await outcomesApi.create(token, visitId, {
        outcome,
        comments: comments.trim() || null,
      });
      setComments("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That outcome could not be saved.");
    } finally {
      setBusy(false);
    }
  };

  const remove = async (outcomeId: string) => {
    if (!token) return;
    try {
      await outcomesApi.remove(token, visitId, outcomeId);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That outcome could not be removed.");
    }
  };

  return (
    <>
      <h2 className="feature-heading">Treatment outcome</h2>
      {outcomes.length === 0 ? (
        <p className="muted">No outcome reported yet.</p>
      ) : (
        <ul className="document-list">
          {outcomes.map((item) => (
            <li key={item.id} className="document-item">
              <span className="document-name">
                {OUTCOME_LABELS[item.outcome as OutcomeType] ?? item.outcome}
              </span>
              {item.comments && <span className="muted">{item.comments}</span>}
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => void remove(item.id)}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="visit-form">
        <label className="field">
          <span className="field-label">How did the dog respond?</span>
          <select
            className="field-input"
            value={outcome}
            onChange={(event) => setOutcome(event.target.value as OutcomeType)}
          >
            {Object.entries(OUTCOME_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field-label">Comments (optional)</span>
          <textarea
            className="field-input field-textarea"
            rows={2}
            value={comments}
            onChange={(event) => setComments(event.target.value)}
          />
        </label>
        <div className="flow-actions">
          <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void submit()}>
            {busy ? "Saving…" : "Report outcome"}
          </button>
        </div>
        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}
      </div>
    </>
  );
}
