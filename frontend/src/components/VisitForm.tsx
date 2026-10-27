import { useState, type FormEvent } from "react";

import type { VisitInput } from "../lib/visitsApi";

type FieldKey = keyof VisitInput;

interface FieldDef {
  key: FieldKey;
  label: string;
  type: "text" | "textarea" | "date" | "datetime-local";
  placeholder?: string;
  rows?: number;
}

/**
 * One field per visit-record requirement (Task 2.3). Every field is optional: a value the
 * owner does not have is left blank, and the backend stores it as "unknown" rather than
 * inventing anything.
 */
const FIELDS: FieldDef[] = [
  { key: "veterinarian_name", label: "Veterinarian's name", type: "text" },
  { key: "clinic_name", label: "Clinic / hospital name", type: "text" },
  { key: "clinic_address", label: "Clinic address", type: "text" },
  { key: "clinic_phone", label: "Clinic phone", type: "text" },
  { key: "clinic_email", label: "Clinic email", type: "text" },
  {
    key: "veterinarian_registration_id",
    label: "Veterinarian registration ID",
    type: "text",
  },
  { key: "visit_date", label: "Visit date and time", type: "datetime-local" },
  { key: "reason_for_visit", label: "Reason for the visit", type: "textarea", rows: 2 },
  { key: "symptoms_reported", label: "Symptoms reported", type: "textarea", rows: 2 },
  {
    key: "diagnosis",
    label: "Veterinarian-confirmed diagnosis",
    type: "textarea",
    rows: 2,
  },
  { key: "examination_findings", label: "Examination findings", type: "textarea", rows: 2 },
  { key: "tests_and_results", label: "Tests and results", type: "textarea", rows: 2 },
  { key: "treatments_prescribed", label: "Treatments prescribed", type: "textarea", rows: 2 },
  { key: "medication_instructions", label: "Medication instructions", type: "textarea", rows: 2 },
  { key: "follow_up_recommendations", label: "Follow-up recommendations", type: "textarea", rows: 2 },
  { key: "follow_up_appointment_date", label: "Follow-up appointment date", type: "date" },
];

function toLocalDateTime(iso: string | null): string {
  // Backend returns "2026-10-15T10:30:00"; a datetime-local input wants "2026-10-15T10:30".
  return iso ? iso.slice(0, 16) : "";
}

function initialValues(initial?: VisitInput): Record<FieldKey, string> {
  const values = {} as Record<FieldKey, string>;
  for (const field of FIELDS) {
    const raw = initial?.[field.key] ?? null;
    values[field.key] =
      field.type === "datetime-local" && raw ? toLocalDateTime(raw) : (raw ?? "");
  }
  return values;
}

function toPayload(values: Record<FieldKey, string>): VisitInput {
  const payload = {} as VisitInput;
  for (const field of FIELDS) {
    const value = values[field.key];
    payload[field.key] =
      field.type === "date" || field.type === "datetime-local" ? value || null : value.trim() || null;
  }
  return payload;
}

export function VisitForm({
  initial,
  submitLabel,
  busy,
  onSubmit,
  onCancel,
}: {
  initial?: VisitInput;
  submitLabel: string;
  busy: boolean;
  onSubmit: (input: VisitInput) => Promise<void>;
  onCancel?: () => void;
}) {
  const [values, setValues] = useState<Record<FieldKey, string>>(() => initialValues(initial));
  const [error, setError] = useState<string | null>(null);

  const set = (key: FieldKey, value: string) =>
    setValues((current) => ({ ...current, [key]: value }));

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    try {
      await onSubmit(toPayload(values));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    }
  };

  return (
    <form onSubmit={(event) => void submit(event)} className="visit-form">
      {FIELDS.map((field) => {
        const common = {
          className: "field-input",
          value: values[field.key],
          onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
            set(field.key, e.target.value),
          placeholder: field.placeholder,
        };
        return (
          <label className="field" key={field.key}>
            <span className="field-label">{field.label}</span>
            {field.type === "textarea" ? (
              <textarea {...common} rows={field.rows ?? 3} className="field-input field-textarea" />
            ) : (
              <input {...common} type={field.type} className="field-input" />
            )}
          </label>
        );
      })}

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
