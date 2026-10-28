import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { MedicationForm } from "../components/MedicationForm";
import { MedicationStatusBadge } from "../components/MedicationStatusBadge";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";
import { medicationsApi, type Medication, type MedicationInput } from "../lib/medicationsApi";

function formatDate(iso: string | null): string {
  if (!iso) return "Not recorded";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "Not recorded" : date.toLocaleDateString();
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
 * One medication record: its full details, an edit form, and its status (Task 2.4). The
 * medication name is always shown as written; a past end date on an active medication is
 * surfaced as a review prompt rather than treated as discontinued (requirement 4).
 */
export function MedicationDetailPage() {
  const { medicationId } = useParams<{ medicationId: string }>();
  const { token } = useAuth();
  const [medication, setMedication] = useState<Medication | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);

  const load = useCallback(async () => {
    if (!token || !medicationId) return;
    try {
      setMedication(await medicationsApi.get(token, medicationId));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That medication record could not be loaded.");
    }
  }, [token, medicationId]);

  useEffect(() => {
    void load();
  }, [load]);

  if (error) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <div className="flow-text">
            <h1 className="flow-heading">Medication record unavailable</h1>
            <p className="muted">{error}</p>
          </div>
          <div className="flow-actions">
            <Link to="/medication" className="btn btn-secondary">
              Back to medication
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!medication) return null;

  if (editing) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <div className="flow-text">
            <h1 className="flow-heading">Edit medication</h1>
          </div>
          <MedicationForm
            initial={medication}
            submitLabel="Save changes"
            busy={false}
            onCancel={() => setEditing(false)}
            onSubmit={async (input: MedicationInput) => {
              if (!token || !medicationId) return;
              await medicationsApi.update(token, medicationId, input);
              setEditing(false);
              await load();
            }}
          />
        </div>
      </div>
    );
  }

  const dose = [medication.dosage_amount, medication.dosage_unit].filter(Boolean).join(" ");

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">{medication.name}</h1>
          <p className="muted">
            <MedicationStatusBadge status={medication.status} />
          </p>
        </div>

        {medication.needs_review && (
          <div className="card urgency-callout">
            <p>
              This medication&apos;s end date has passed. Review whether {medication.name} is
              still being taken and update its status.
            </p>
          </div>
        )}

        <div className="flow-actions">
          <button type="button" className="btn btn-primary" onClick={() => setEditing(true)}>
            Edit
          </button>
          <Link to="/medication" className="btn btn-secondary">
            Back to medication
          </Link>
        </div>

        <div className="profile-grid">
          <Row label="Brand name" value={medication.brand_name} />
          <Row label="Strength / concentration" value={medication.strength} />
          <Row label="Dosage" value={dose} />
          <Row label="Route" value={medication.route} />
          <Row label="Frequency / timing" value={medication.frequency} />
          <Row label="Duration" value={medication.duration} />
          <div className="profile-field">
            <span className="field-label">Start date</span>
            <span className="profile-value">{formatDate(medication.start_date)}</span>
          </div>
          <div className="profile-field">
            <span className="field-label">End date</span>
            <span className="profile-value">{formatDate(medication.end_date)}</span>
          </div>
          <Row label="Prescribing veterinarian" value={medication.prescribing_veterinarian} />
          <Row label="Instructions" value={medication.instructions} />
          <Row label="Known warnings" value={medication.warnings} />
          {medication.visit_id && (
            <div className="profile-field">
              <span className="field-label">Linked visit</span>
              <Link to={`/history/${medication.visit_id}`} className="profile-value">
                View visit
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
