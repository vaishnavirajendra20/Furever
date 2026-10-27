import { Link } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";

/**
 * AI Assist section hub (Task 2.2). Two entry points:
 *
 * 1. The existing symptom-based disease assessment (the Part 9 triage conversation).
 * 2. A separate workflow for results already obtained from a veterinarian - which lives in
 *    History, where vet visits and their extracted/manual results are recorded (Task 2.3).
 *
 * Nothing here replaces the triage conversation; it stays exactly as built.
 */
export function AssistPage() {
  const { dog } = useAuth();

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">AI Assist</h1>
          <p className="muted">
            How would you like to check on {dog?.name ?? "your dog"}?
          </p>
        </div>
      </div>

      <div className="card flow-panel">
        <div className="flow-text">
          <h2 className="flow-heading">Check symptoms</h2>
          <p className="muted">
            Answer a few questions about how your dog is feeling and get a sense of how
            urgently they may need a vet, plus possible things to look out for.
          </p>
        </div>
        <div className="flow-actions">
          <Link to="/triage" className="btn btn-primary">
            Start symptom assessment
          </Link>
        </div>
      </div>

      <div className="card flow-panel">
        <div className="flow-text">
          <h2 className="flow-heading">Record vet results</h2>
          <p className="muted">
            Already seen a veterinarian? Enter or upload the results of that visit so they
            sit alongside your dog&apos;s history.
          </p>
        </div>
        <div className="flow-actions">
          <Link to="/assist/scan" className="btn btn-primary">
            Add vet visit results
          </Link>
          <Link to="/history" className="btn btn-secondary">
            Go to History
          </Link>
        </div>
      </div>
    </div>
  );
}
