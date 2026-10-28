import { useNavigate } from "react-router-dom";

import { MedicationForm } from "../components/MedicationForm";
import { useAuth } from "../hooks/useAuth";
import { medicationsApi, type MedicationInput } from "../lib/medicationsApi";

/**
 * Manual entry of a new medication (Task 2.4 requirement 2). On save, opens the new record's
 * detail page.
 */
export function NewMedicationPage() {
  const { token } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">Add a medication</h1>
          <p className="muted">
            Record a medication your dog is taking. Leave anything you don&apos;t know blank.
          </p>
        </div>

        <MedicationForm
          submitLabel="Save medication"
          busy={false}
          onCancel={() => navigate("/medication")}
          onSubmit={async (input: MedicationInput) => {
            if (!token) return;
            const medication = await medicationsApi.create(token, input);
            navigate(`/medication/${medication.id}`);
          }}
        />
      </div>
    </div>
  );
}
