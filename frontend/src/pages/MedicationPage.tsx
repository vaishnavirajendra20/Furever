import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { MedicationStatusBadge } from "../components/MedicationStatusBadge";
import { useAuth } from "../hooks/useAuth";
import { medicationsApi, type Medication } from "../lib/medicationsApi";

function dosageSummary(medication: Medication): string {
  const dose = [medication.dosage_amount, medication.dosage_unit].filter(Boolean).join(" ");
  const parts = [dose, medication.frequency].filter(Boolean);
  return parts.join(", ");
}

/**
 * Current Medication section (Task 2.4). Lists every recorded medication newest-first with
 * its dosage summary and status; "Add medication" opens manual entry. An active medication
 * whose end date has passed is flagged for review rather than silently hidden (requirement 4).
 */
export function MedicationPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [medications, setMedications] = useState<Medication[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    medicationsApi
      .list(token)
      .then(setMedications)
      .catch((e: Error) => setError(e.message));
  }, [token]);

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">Current medication</h1>
          <p className="muted">Medications your dog is taking, with their instructions and status.</p>
        </div>

        <div className="flow-actions">
          <button type="button" className="btn btn-primary" onClick={() => navigate("/medication/new")}>
            Add medication
          </button>
        </div>

        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        {medications === null && !error && <p className="muted">Loading…</p>}

        {medications !== null && medications.length === 0 && (
          <p className="muted">No medications recorded yet. Add one to track what your dog is taking.</p>
        )}

        {medications !== null && medications.length > 0 && (
          <ul className="med-list">
            {medications.map((medication) => (
              <li key={medication.id}>
                <Link to={`/medication/${medication.id}`} className="med-card">
                  <span className="med-card-main">
                    {medication.name}
                    {dosageSummary(medication) ? ` — ${dosageSummary(medication)}` : ""}
                  </span>
                  <span className="med-card-meta">
                    <MedicationStatusBadge status={medication.status} />
                    {medication.needs_review && <span className="med-review">Review</span>}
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
