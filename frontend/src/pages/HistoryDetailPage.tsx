import { useCallback, useEffect, useState, type ChangeEvent } from "react";
import { Link, useParams } from "react-router-dom";

import { TreatmentOutcomeSection } from "../components/TreatmentOutcomeSection";
import { VetLinkSection } from "../components/VetLinkSection";
import { VisitForm } from "../components/VisitForm";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";
import {
  downloadDocument,
  visitsApi,
  type VisitDetail,
  type VisitInput,
} from "../lib/visitsApi";

function formatDate(iso: string | null): string {
  if (!iso) return "Unknown date";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "Unknown date" : date.toLocaleString();
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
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
 * One veterinary visit: its full record, an edit form, and its preserved documents
 * (Task 2.3). The diagnosis is always shown as veterinarian-confirmed; AI possibilities
 * are never listed here.
 */
export function HistoryDetailPage() {
  const { visitId } = useParams<{ visitId: string }>();
  const { token } = useAuth();
  const [visit, setVisit] = useState<VisitDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!token || !visitId) return;
    try {
      setVisit(await visitsApi.get(token, visitId));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That visit record could not be loaded.");
    }
  }, [token, visitId]);

  useEffect(() => {
    void load();
  }, [load]);

  const onChooseFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !token || !visitId) return;
    setUploading(true);
    setUploadError(null);
    try {
      await visitsApi.uploadDocument(token, visitId, file);
      await load();
    } catch (err) {
      setUploadError(err instanceof ApiError ? err.message : "That document could not be uploaded.");
    } finally {
      setUploading(false);
    }
  };

  if (error) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <div className="flow-text">
            <h1 className="flow-heading">Visit record unavailable</h1>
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

  if (!visit) return null;

  if (editing) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <div className="flow-text">
            <h1 className="flow-heading">Edit visit</h1>
          </div>
          <VisitForm
            initial={visit}
            submitLabel="Save changes"
            busy={false}
            onCancel={() => setEditing(false)}
            onSubmit={async (input: VisitInput) => {
              if (!token || !visitId) return;
              await visitsApi.update(token, visitId, input);
              setEditing(false);
              await load();
            }}
          />
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">{formatDate(visit.visit_date)}</h1>
          <p className="muted">
            {visit.reason_for_visit ?? "Visit"} · {visit.veterinarian_name ?? "Unknown veterinarian"}
            {visit.clinic_name ? ` · ${visit.clinic_name}` : ""}
          </p>
        </div>

        <div className="flow-actions">
          <button type="button" className="btn btn-primary" onClick={() => setEditing(true)}>
            Edit
          </button>
          <Link to="/history" className="btn btn-secondary">
            Back to History
          </Link>
        </div>

        <div className="profile-grid">
          <div className="profile-field">
            <span className="field-label">Veterinarian</span>
            <span className="profile-value">{visit.veterinarian_name ?? "Unknown"}</span>
          </div>
          <div className="profile-field">
            <span className="field-label">Clinic / hospital</span>
            <span className="profile-value">{visit.clinic_name ?? "Unknown"}</span>
          </div>
          <Row label="Clinic address" value={visit.clinic_address} />
          <Row label="Clinic phone" value={visit.clinic_phone} />
          <Row label="Clinic email" value={visit.clinic_email} />
          <Row label="Veterinarian registration ID" value={visit.veterinarian_registration_id} />
          <Row label="Reason for visit" value={visit.reason_for_visit} />
          <Row label="Symptoms reported" value={visit.symptoms_reported} />
          <Row label="Diagnosis (veterinarian-confirmed)" value={visit.diagnosis} />
          <Row label="Examination findings" value={visit.examination_findings} />
          <Row label="Tests and results" value={visit.tests_and_results} />
          <Row label="Treatments prescribed" value={visit.treatments_prescribed} />
          <Row label="Medication instructions" value={visit.medication_instructions} />
          <Row label="Follow-up recommendations" value={visit.follow_up_recommendations} />
          <Row label="Follow-up appointment" value={visit.follow_up_appointment_date} />
        </div>

        <h2 className="feature-heading">Veterinarian</h2>
        <VetLinkSection
          visitId={visit.id}
          vetName={visit.veterinarian_name}
          vetRegistrationId={visit.veterinarian_registration_id}
          veterinarianId={visit.veterinarian_id}
          onLinked={() => void load()}
        />

        <TreatmentOutcomeSection visitId={visit.id} />

        <h2 className="feature-heading">Documents</h2>
        {visit.documents.length === 0 ? (
          <p className="muted">No documents attached to this visit.</p>
        ) : (
          <ul className="document-list">
            {visit.documents.map((document) => (
              <li key={document.id} className="document-item">
                <span className="document-name">{document.original_filename}</span>
                <span className="muted">{formatSize(document.size_bytes)}</span>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() =>
                    void downloadDocument(token!, visit.id, document.id, document.original_filename)
                  }
                >
                  Download
                </button>
              </li>
            ))}
          </ul>
        )}

        <div className="document-upload">
          <label className="btn btn-secondary">
            {uploading ? "Uploading…" : "Attach document"}
            <input type="file" className="document-upload-input" onChange={(e) => void onChooseFile(e)} />
          </label>
          {uploadError && (
            <p className="auth-error" role="alert">
              {uploadError}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
