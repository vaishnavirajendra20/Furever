import { useNavigate } from "react-router-dom";

import { VisitForm } from "../components/VisitForm";
import { useAuth } from "../hooks/useAuth";
import { visitsApi, type VisitInput } from "../lib/visitsApi";

/**
 * Manual entry of a new veterinary visit (Task 2.3 requirement 1). On save, opens the new
 * record's detail page so documents can be attached.
 */
export function NewVisitPage() {
  const { token } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">Add a vet visit</h1>
          <p className="muted">
            Record a visit you already had. Leave anything you don&apos;t know blank.
          </p>
        </div>

        <VisitForm
          submitLabel="Save visit"
          busy={false}
          onCancel={() => navigate("/history")}
          onSubmit={async (input: VisitInput) => {
            if (!token) return;
            const visit = await visitsApi.create(token, input);
            navigate(`/history/${visit.id}`);
          }}
        />
      </div>
    </div>
  );
}
