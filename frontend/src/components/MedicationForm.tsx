import { useEffect, useState, type FormEvent } from "react";

import { useAuth } from "../hooks/useAuth";
import type { Medication, MedicationInput, MedicationStatus } from "../lib/medicationsApi";
import { visitsApi, type Visit } from "../lib/visitsApi";

const STATUS_OPTIONS: { value: MedicationStatus; label: string }[] = [
  { value: "active", label: "Active" },
  { value: "completed", label: "Completed" },
  { value: "discontinued", label: "Discontinued" },
  { value: "unconfirmed", label: "Unconfirmed" },
];

interface Values {
  name: string;
  brand_name: string;
  prescribing_veterinarian: string;
  strength: string;
  dosage_amount: string;
  dosage_unit: string;
  route: string;
  frequency: string;
  duration: string;
  start_date: string;
  end_date: string;
  instructions: string;
  warnings: string;
  status: MedicationStatus;
  visit_id: string;
}

function emptyValues(initial?: Medication): Values {
  return {
    name: initial?.name ?? "",
    brand_name: initial?.brand_name ?? "",
    prescribing_veterinarian: initial?.prescribing_veterinarian ?? "",
    strength: initial?.strength ?? "",
    dosage_amount: initial?.dosage_amount ?? "",
    dosage_unit: initial?.dosage_unit ?? "",
    route: initial?.route ?? "",
    frequency: initial?.frequency ?? "",
    duration: initial?.duration ?? "",
    start_date: initial?.start_date ?? "",
    end_date: initial?.end_date ?? "",
    instructions: initial?.instructions ?? "",
    warnings: initial?.warnings ?? "",
    status: initial?.status ?? "active",
    visit_id: initial?.visit_id ?? "",
  };
}

function toPayload(values: Values): MedicationInput {
  const text = (value: string) => value.trim() || null;
  return {
    name: values.name.trim(),
    visit_id: values.visit_id || null,
    prescribing_veterinarian: text(values.prescribing_veterinarian),
    brand_name: text(values.brand_name),
    strength: text(values.strength),
    dosage_amount: text(values.dosage_amount),
    dosage_unit: text(values.dosage_unit),
    route: text(values.route),
    frequency: text(values.frequency),
    duration: text(values.duration),
    start_date: values.start_date || null,
    end_date: values.end_date || null,
    instructions: text(values.instructions),
    warnings: text(values.warnings),
    status: values.status,
  };
}

function formatVisitDate(iso: string | null): string {
  if (!iso) return "Visit";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "Visit" : date.toLocaleDateString();
}

/**
 * Manual medication entry (Task 2.4 requirement 2). Every field other than the name is
 * optional: a value the owner does not have is left blank and stored as "unknown". Status
 * defaults to "active" for a new record; the owner can mark a course completed or
 * discontinued when that is what happened.
 */
export function MedicationForm({
  initial,
  submitLabel,
  busy,
  onSubmit,
  onCancel,
}: {
  initial?: Medication;
  submitLabel: string;
  busy: boolean;
  onSubmit: (input: MedicationInput) => Promise<void>;
  onCancel?: () => void;
}) {
  const { token } = useAuth();
  const [values, setValues] = useState<Values>(() => emptyValues(initial));
  const [visits, setVisits] = useState<Visit[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    visitsApi
      .list(token)
      .then(setVisits)
      .catch(() => setVisits([]));
  }, [token]);

  const set = (key: keyof Values, value: string) =>
    setValues((current) => ({ ...current, [key]: value }));

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!values.name.trim()) {
      setError("The medication name is required.");
      return;
    }
    setError(null);
    try {
      await onSubmit(toPayload(values));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    }
  };

  return (
    <form onSubmit={(event) => void submit(event)} className="visit-form">
      <label className="field">
        <span className="field-label">Medication name</span>
        <input
          className="field-input"
          value={values.name}
          onChange={(e) => set("name", e.target.value)}
          required
          placeholder="e.g. Amoxicillin"
        />
      </label>

      <div className="auth-row">
        <label className="field">
          <span className="field-label">Brand name</span>
          <input
            className="field-input"
            value={values.brand_name}
            onChange={(e) => set("brand_name", e.target.value)}
          />
        </label>
        <label className="field">
          <span className="field-label">Strength / concentration</span>
          <input
            className="field-input"
            value={values.strength}
            onChange={(e) => set("strength", e.target.value)}
            placeholder="e.g. 250 mg"
          />
        </label>
      </div>

      <div className="auth-row">
        <label className="field">
          <span className="field-label">Dosage amount</span>
          <input
            className="field-input"
            value={values.dosage_amount}
            onChange={(e) => set("dosage_amount", e.target.value)}
            placeholder="e.g. 1 tablet"
          />
        </label>
        <label className="field">
          <span className="field-label">Route</span>
          <input
            className="field-input"
            value={values.route}
            onChange={(e) => set("route", e.target.value)}
            placeholder="e.g. by mouth"
          />
        </label>
      </div>

      <div className="auth-row">
        <label className="field">
          <span className="field-label">Frequency / timing</span>
          <input
            className="field-input"
            value={values.frequency}
            onChange={(e) => set("frequency", e.target.value)}
            placeholder="e.g. twice daily with food"
          />
        </label>
        <label className="field">
          <span className="field-label">Duration</span>
          <input
            className="field-input"
            value={values.duration}
            onChange={(e) => set("duration", e.target.value)}
            placeholder="e.g. 10 days"
          />
        </label>
      </div>

      <div className="auth-row">
        <label className="field">
          <span className="field-label">Start date</span>
          <input
            className="field-input"
            type="date"
            value={values.start_date}
            onChange={(e) => set("start_date", e.target.value)}
          />
        </label>
        <label className="field">
          <span className="field-label">End date</span>
          <input
            className="field-input"
            type="date"
            value={values.end_date}
            onChange={(e) => set("end_date", e.target.value)}
          />
        </label>
      </div>

      <label className="field">
        <span className="field-label">Prescribing veterinarian</span>
        <input
          className="field-input"
          value={values.prescribing_veterinarian}
          onChange={(e) => set("prescribing_veterinarian", e.target.value)}
        />
      </label>

      <label className="field">
        <span className="field-label">Linked visit (optional)</span>
        <select
          className="field-input"
          value={values.visit_id}
          onChange={(e) => set("visit_id", e.target.value)}
        >
          <option value="">Not linked to a visit</option>
          {visits.map((visit) => (
            <option key={visit.id} value={visit.id}>
              {formatVisitDate(visit.visit_date)}
              {visit.reason_for_visit ? ` — ${visit.reason_for_visit}` : ""}
            </option>
          ))}
        </select>
      </label>

      <label className="field">
        <span className="field-label">Status</span>
        <select
          className="field-input"
          value={values.status}
          onChange={(e) => set("status", e.target.value as MedicationStatus)}
        >
          {STATUS_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>

      <label className="field">
        <span className="field-label">Additional instructions</span>
        <textarea
          className="field-input field-textarea"
          rows={2}
          value={values.instructions}
          onChange={(e) => set("instructions", e.target.value)}
        />
      </label>

      <label className="field">
        <span className="field-label">Known warnings</span>
        <textarea
          className="field-input field-textarea"
          rows={2}
          value={values.warnings}
          onChange={(e) => set("warnings", e.target.value)}
          placeholder="e.g. may cause drowsiness"
        />
      </label>

      {error && (
        <p className="auth-error" role="alert">
          {error}
        </p>
      )}

      <div className="flow-actions">
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {submitLabel}
        </button>
        {onCancel && (
          <button type="button" className="btn btn-secondary" disabled={busy} onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
