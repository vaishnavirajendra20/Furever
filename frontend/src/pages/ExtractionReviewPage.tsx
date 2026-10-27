import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import {
  extractionsApi,
  type ExtractedMedication,
  type Extraction,
  type ExtractionData,
} from "../lib/extractionsApi";
import { pageImageUrl, scansApi, type Scan } from "../lib/scansApi";

type StringKey =
  | "veterinarian_name"
  | "clinic_name"
  | "clinic_address"
  | "clinic_phone"
  | "clinic_email"
  | "veterinarian_registration_id"
  | "visit_date"
  | "document_type"
  | "patient_name"
  | "patient_breed"
  | "patient_age"
  | "reason_for_visit"
  | "symptoms_reported"
  | "diagnosis"
  | "examination_findings"
  | "treatments_prescribed"
  | "follow_up_recommendations"
  | "follow_up_appointment_date";

const FIELD_LABELS: Record<StringKey, string> = {
  veterinarian_name: "Veterinarian's name",
  clinic_name: "Clinic / hospital name",
  clinic_address: "Clinic address",
  clinic_phone: "Clinic phone",
  clinic_email: "Clinic email",
  veterinarian_registration_id: "Veterinarian registration ID",
  visit_date: "Visit date",
  document_type: "Document type",
  patient_name: "Patient name",
  patient_breed: "Patient breed",
  patient_age: "Patient age",
  reason_for_visit: "Reason for visit",
  symptoms_reported: "Symptoms reported",
  diagnosis: "Veterinarian-confirmed diagnosis",
  examination_findings: "Examination findings",
  treatments_prescribed: "Treatments prescribed",
  follow_up_recommendations: "Follow-up recommendations",
  follow_up_appointment_date: "Follow-up appointment date",
};

const GROUPS: { title: string; keys: StringKey[] }[] = [
  {
    title: "Veterinarian and clinic",
    keys: [
      "veterinarian_name",
      "clinic_name",
      "clinic_address",
      "clinic_phone",
      "clinic_email",
      "veterinarian_registration_id",
      "visit_date",
      "document_type",
    ],
  },
  {
    title: "Patient",
    keys: ["patient_name", "patient_breed", "patient_age"],
  },
  {
    title: "Visit information",
    keys: [
      "reason_for_visit",
      "symptoms_reported",
      "examination_findings",
      "treatments_prescribed",
      "follow_up_recommendations",
      "follow_up_appointment_date",
    ],
  },
  {
    title: "Diagnosis and test results",
    keys: ["diagnosis"],
  },
];

const MED_FIELDS: { key: keyof ExtractedMedication; label: string }[] = [
  { key: "name_as_written", label: "Medication name" },
  { key: "strength", label: "Strength (e.g. 250 mg)" },
  { key: "dosage_amount", label: "Dose amount (e.g. one tablet)" },
  { key: "dosage_unit", label: "Dose unit" },
  { key: "frequency", label: "Frequency (e.g. twice daily)" },
  { key: "duration", label: "Duration (e.g. 10 days)" },
  { key: "instructions", label: "Instructions" },
];

function emptyMedication(): ExtractedMedication {
  return {
    name_as_written: null,
    normalized_name: null,
    brand_name: null,
    strength: null,
    dosage_amount: null,
    dosage_unit: null,
    route: null,
    frequency: null,
    duration: null,
    start_date: null,
    end_date: null,
    instructions: null,
    warnings: null,
  };
}

/**
 * Extraction review screen (Task 3.3). Shows the original document next to the structured
 * fields the local AI extracted, grouped by category, with uncertain fields and any
 * document-to-dog mismatch surfaced. The owner edits, then confirms (saving to
 * History/Medication is Task 3.4) or cancels.
 */
export function ExtractionReviewPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const { scanId } = useParams<{ scanId: string }>();

  const [extraction, setExtraction] = useState<Extraction | null>(null);
  const [data, setData] = useState<ExtractionData | null>(null);
  const [pageUrls, setPageUrls] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // React StrictMode intentionally re-runs mount effects in development. Keep the in-flight
  // request so both effect executions share one backend extraction instead of racing two
  // POSTs for the same scan. A refresh/remount gets a fresh request and can still retry.
  const extractionRequestRef = useRef<{
    scanId: string;
    promise: ReturnType<typeof extractionsApi.extract>;
  } | null>(null);

  useEffect(() => {
    if (!token || !scanId) return;
    let cancelled = false;

    (async () => {
      setError(null);
      try {
        const cached = extractionRequestRef.current;
        const extractionPromise =
          cached?.scanId === scanId
            ? cached.promise
            : extractionsApi.extract(token, scanId);
        if (!cached || cached.scanId !== scanId) {
          extractionRequestRef.current = { scanId, promise: extractionPromise };
        }
        const extractionResult = await extractionPromise;
        if (cancelled) return;
        setExtraction(extractionResult);
        setData(extractionResult.data);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Something went wrong.");
        return;
      }

      // Load the original document image(s) for side-by-side review.
      try {
        const scan: Scan = await scansApi.get(token, scanId);
        if (cancelled) return;
        const urls = await Promise.all(
          scan.pages.map((page) => pageImageUrl(token, scanId, page.id)),
        );
        if (!cancelled) setPageUrls(urls);
      } catch {
        // The image is a convenience; the editable fields still work without it.
      }
    })();

    return () => {
      cancelled = true;
      setPageUrls((current) => {
        current.forEach((url) => URL.revokeObjectURL(url));
        return [];
      });
    };
  }, [token, scanId]);

  const setField = (key: StringKey, value: string) =>
    setData((current) => (current ? { ...current, [key]: value } : current));

  const setMedField = (index: number, key: keyof ExtractedMedication, value: string) =>
    setData((current) => {
      if (!current) return current;
      const medications = current.medications.map((med, i) =>
        i === index ? { ...med, [key]: value } : med,
      );
      return { ...current, medications };
    });

  const save = async () => {
    if (!token || !extraction || !data) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await extractionsApi.update(token, extraction.id, data);
      setExtraction(updated);
      setData(updated.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save your changes.");
    } finally {
      setBusy(false);
    }
  };

  const confirm = async () => {
    if (!token || !extraction || !data) return;
    setBusy(true);
    setError(null);
    try {
      // Persist the owner's latest edits first, so the saved record matches what is on
      // screen even if they never clicked "Save changes".
      const updated = await extractionsApi.update(token, extraction.id, data);
      await extractionsApi.confirm(token, updated.id);
      navigate("/history");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not confirm the record.");
      setBusy(false);
    }
  };

  const cancel = async () => {
    if (!token || !extraction) return;
    setBusy(true);
    try {
      await extractionsApi.cancel(token, extraction.id);
    } finally {
      navigate("/assist", { replace: true });
    }
  };

  if (error && !extraction) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <p className="auth-error" role="alert">
            {error}
          </p>
          <div className="flow-actions">
            <Link to="/history/new" className="btn btn-primary">
              Enter details by hand
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!data || !extraction) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <p className="muted">Reading the document…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">Review the details</h1>
          <p className="muted">
            These details were read from your document. Check them against the original,
            correct anything that is wrong, then confirm.
          </p>
        </div>
      </div>

      {extraction.mismatch_fields.length > 0 && (
        <div className="card flow-panel doc-mismatch">
          <p>
            <strong>This document may be for a different dog.</strong> The document&apos;s{" "}
            {extraction.mismatch_fields
              .map((f) => FIELD_LABELS[f as StringKey] ?? f)
              .join(" and ")}{" "}
            does not match your dog&apos;s profile. Please check that this is the right
            document before continuing.
          </p>
        </div>
      )}

      {data.uncertain_fields.length > 0 && (
        <div className="card flow-panel">
          <p className="muted">
            Some fields could not be read confidently:{" "}
            {data.uncertain_fields.join(", ") || "none"}. Please check them carefully.
          </p>
        </div>
      )}

      <div className="card flow-panel">
        <h2 className="feature-heading">Original document</h2>
        {pageUrls.length === 0 ? (
          <p className="muted">Document image unavailable.</p>
        ) : (
          <div className="doc-page-grid">
            {pageUrls.map((url, index) => (
              <img key={url} src={url} alt={`Page ${index + 1}`} className="doc-page-thumb" />
            ))}
          </div>
        )}

        {GROUPS.map((group) => (
          <div key={group.title}>
            <h3 className="feature-heading">{group.title}</h3>
            {group.keys.map((key) => (
              <label className="field" key={key}>
                <span className="field-label">{FIELD_LABELS[key]}</span>
                <input
                  className="field-input"
                  value={data[key] ?? ""}
                  onChange={(e) => setField(key, e.target.value)}
                />
              </label>
            ))}

            {group.title === "Diagnosis and test results" && (
              <>
                <label className="field">
                  <span className="field-label">Differential diagnoses (one per line)</span>
                  <textarea
                    className="field-input field-textarea"
                    rows={2}
                    value={data.differential_diagnoses.join("\n")}
                    onChange={(e) =>
                      setData((current) =>
                        current
                          ? {
                              ...current,
                              differential_diagnoses: e.target.value
                                .split("\n")
                                .map((s) => s.trim())
                                .filter(Boolean),
                            }
                          : current,
                      )
                    }
                  />
                </label>
                <label className="field">
                  <span className="field-label">Tests and results (one per line)</span>
                  <textarea
                    className="field-input field-textarea"
                    rows={2}
                    value={data.tests_and_results.join("\n")}
                    onChange={(e) =>
                      setData((current) =>
                        current
                          ? {
                              ...current,
                              tests_and_results: e.target.value
                                .split("\n")
                                .map((s) => s.trim())
                                .filter(Boolean),
                            }
                          : current,
                      )
                    }
                  />
                </label>
              </>
            )}
          </div>
        ))}

        <h3 className="feature-heading">Medications</h3>
        {data.medications.length === 0 && <p className="muted">No medications read.</p>}
        {data.medications.map((med, index) => (
          <div className="doc-medication" key={index}>
            <span className="doc-page-number">Medication {index + 1}</span>
            {MED_FIELDS.map((field) => (
              <label className="field" key={field.key}>
                <span className="field-label">{field.label}</span>
                <input
                  className="field-input"
                  value={med[field.key] ?? ""}
                  onChange={(e) => setMedField(index, field.key, e.target.value)}
                />
              </label>
            ))}
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() =>
                setData((current) =>
                  current
                    ? {
                        ...current,
                        medications: current.medications.filter((_, i) => i !== index),
                      }
                    : current,
                )
              }
            >
              Remove this medication
            </button>
          </div>
        ))}
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() =>
            setData((current) =>
              current
                ? { ...current, medications: [...current.medications, emptyMedication()] }
                : current,
            )
          }
        >
          Add a medication
        </button>

        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        <div className="flow-actions">
          <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void save()}>
            Save changes
          </button>
          <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void confirm()}>
            Confirm
          </button>
          <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void cancel()}>
            Cancel import
          </button>
        </div>
      </div>
    </div>
  );
}
