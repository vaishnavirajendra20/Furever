import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { assessmentsApi, type Assessment } from "../lib/assessmentsApi";
import { visitsApi, type Visit } from "../lib/visitsApi";

function formatDate(iso: string | null): string {
  if (!iso) return "Unknown date";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "Unknown date" : date.toLocaleDateString();
}

/**
 * The dog's history (Tasks 2.3 + 2.5). Two clearly separated lists:
 *
 * 1. **Vet visits** - veterinarian-confirmed records, entered by hand or attached from a
 *    visit the owner already had.
 * 2. **AI assessments** - the output of the symptom triage, labelled AI-generated and never
 *    presented as a diagnosis (requirement 11: keep the two apart).
 */
export function HistoryPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [visits, setVisits] = useState<Visit[] | null>(null);
  const [assessments, setAssessments] = useState<Assessment[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    visitsApi.list(token).then(setVisits).catch((e: Error) => setError(e.message));
    assessmentsApi.list(token).then(setAssessments).catch((e: Error) => setError(e.message));
  }, [token]);

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">History</h1>
          <p className="muted">Veterinary visits and AI symptom checks for your dog.</p>
        </div>

        <div className="flow-actions">
          <button type="button" className="btn btn-primary" onClick={() => navigate("/history/new")}>
            Add visit
          </button>
        </div>

        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        <h2 className="feature-heading">Vet visits</h2>
        {visits === null && !error && <p className="muted">Loading…</p>}
        {visits !== null && visits.length === 0 && (
          <p className="muted">No vet visits recorded yet.</p>
        )}
        {visits !== null && visits.length > 0 && (
          <ul className="visit-list">
            {visits.map((visit) => (
              <li key={visit.id}>
                <Link to={`/history/${visit.id}`} className="visit-card">
                  <span className="visit-card-date">{formatDate(visit.visit_date)}</span>
                  <span className="visit-card-main">
                    {visit.reason_for_visit ?? "Visit"}
                    {visit.diagnosis ? ` — ${visit.diagnosis}` : ""}
                  </span>
                  <span className="visit-card-vet muted">
                    {visit.veterinarian_name ?? "Unknown veterinarian"}
                    {visit.clinic_name ? ` · ${visit.clinic_name}` : ""}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}

        <h2 className="feature-heading">AI assessments</h2>
        {assessments === null && !error && <p className="muted">Loading…</p>}
        {assessments !== null && assessments.length === 0 && (
          <p className="muted">No symptom assessments yet.</p>
        )}
        {assessments !== null && assessments.length > 0 && (
          <ul className="visit-list">
            {assessments.map((assessment) => (
              <li key={assessment.id}>
                <Link to={`/history/assessment/${assessment.id}`} className="visit-card">
                  <span className="visit-card-date">
                    {formatDate(assessment.created_at)} · {assessment.urgency.replaceAll("_", " ")}
                  </span>
                  <span className="visit-card-main">
                    <span className="badge-ai">AI assessment</span>{" "}
                    {assessment.present_symptoms.length > 0
                      ? assessment.present_symptoms.join(", ")
                      : "No symptoms reported"}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
