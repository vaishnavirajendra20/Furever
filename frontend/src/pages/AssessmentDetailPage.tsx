import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { UrgencyBadge } from "../components/UrgencyBadge";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";
import { assessmentsApi, type Assessment } from "../lib/assessmentsApi";
import type { UrgencyLevel } from "../lib/triageApi";

function formatDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "Unknown date" : date.toLocaleString();
}

function Row({ label, value }: { label: string; value: string | null }) {
  if (!value) return null;
  return (
    <div className="profile-field">
      <span className="field-label">{label}</span>
      <span className="profile-value">{value}</span>
    </div>
  );
}

/**
 * One saved AI symptom assessment (Task 2.5). Shown in the dog's History with an explicit
 * AI-generated label and no "diagnosis" anywhere - the distinction between an AI
 * possibility and a veterinarian-confirmed diagnosis is preserved here, on screen.
 */
export function AssessmentDetailPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const { token } = useAuth();
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !assessmentId) return;
    assessmentsApi
      .get(token, assessmentId)
      .then(setAssessment)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "That assessment could not be loaded."),
      );
  }, [token, assessmentId]);

  if (error) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <div className="flow-text">
            <h1 className="flow-heading">Assessment unavailable</h1>
            <p className="muted">{error}</p>
          </div>
          <div className="flow-actions">
            <Link to="/history" className="btn btn-secondary">
              Back to History
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!assessment) return null;

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <span className="badge-ai">AI assessment</span>
          <h1 className="flow-heading">{formatDate(assessment.created_at)}</h1>
          <p className="muted">
            Possible conditions to discuss with a veterinarian — not a diagnosis.
          </p>
        </div>

        <UrgencyBadge level={assessment.urgency as UrgencyLevel} />

        {assessment.triggered_red_flags.length > 0 && (
          <div className="card urgency-callout">
            <p>
              An emergency warning sign was reported at the time of this assessment. Please
              seek veterinary care right away.
            </p>
          </div>
        )}

        {assessment.present_symptoms.length > 0 && (
          <div className="profile-grid">
            <div className="profile-field">
              <span className="field-label">Reported symptoms</span>
              <span className="profile-value">{assessment.present_symptoms.join(", ")}</span>
            </div>
          </div>
        )}

        <Row label="When it started" value={assessment.onset} />
        <Row label="How long it lasted" value={assessment.duration} />
        <Row label="How it was changing" value={assessment.severity_trend} />

        {assessment.possible_explanations.length > 0 && (
          <div>
            <h2 className="feature-heading">Possible explanations</h2>
            <ul className="next-list">
              {assessment.possible_explanations.map((explanation) => (
                <li key={explanation.label}>
                  <strong>Possible: {explanation.label}</strong>
                  {explanation.supporting_observations.length > 0 && (
                    <ul className="sub-list">
                      {explanation.supporting_observations.map((observation) => (
                        <li key={observation}>{observation}</li>
                      ))}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        {assessment.recommended_next_steps.length > 0 && (
          <div>
            <h2 className="feature-heading">Recommended next steps</h2>
            <ul className="next-list">
              {assessment.recommended_next_steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ul>
          </div>
        )}

        {assessment.what_to_monitor.length > 0 && (
          <div>
            <h2 className="feature-heading">What to watch for</h2>
            <ul className="next-list">
              {assessment.what_to_monitor.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        {assessment.breed_context.length > 0 && (
          <div>
            <h2 className="feature-heading">Breed-linked context</h2>
            <ul className="next-list">
              {assessment.breed_context.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </div>
        )}

        <p className="disclaimer">
          This is decision support based on what was described, not a diagnosis. Only a
          veterinarian who can examine your dog can tell you what is actually wrong.
        </p>

        <div className="flow-actions">
          <Link to="/history" className="btn btn-secondary">
            Back to History
          </Link>
        </div>
      </div>
    </div>
  );
}
