import { useState } from "react";
import { Link } from "react-router-dom";

import type { RegistryCareSummary } from "../lib/api";

function label(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function CareEscalationPanel({
  summary,
  dogId,
}: {
  summary: RegistryCareSummary;
  dogId: string;
}) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const urgent = summary.escalation.priority === "high";

  const copySummary = async () => {
    if (!navigator.clipboard) {
      setCopyError(true);
      return;
    }
    try {
      await navigator.clipboard.writeText(summary.shareable_text);
      setCopyError(false);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2200);
    } catch {
      setCopyError(true);
    }
  };

  return (
    <section
      className={`registry-escalation registry-escalation-${summary.escalation.priority}`}
      aria-labelledby="care-escalation-heading"
      role={urgent ? "alert" : undefined}
    >
      <div className="registry-escalation-heading">
        <div>
          <p className="eyebrow">Care action</p>
          <h2 id="care-escalation-heading">{summary.escalation.heading}</h2>
        </div>
        <span className="registry-escalation-badge">{summary.escalation.label}</span>
      </div>
      <p>{summary.escalation.message}</p>
      <p className="registry-escalation-action"><strong>Next step:</strong> {summary.escalation.action}.</p>
      {summary.last_reported_area && (
        <p className="registry-help">
          Approximate last reported area: {summary.last_reported_area.label} ({label(summary.last_reported_area.precision)}).
          Exact GPS is never included in this summary.
        </p>
      )}
      {summary.escalation.show_rescue_guidance && (
        <p className="registry-help">
          If the dog is frightened, injured, or unsafe to approach, contact a local rescue or animal-welfare team
          rather than attempting care yourself.
        </p>
      )}
      <div className="registry-escalation-actions">
        {summary.escalation.show_vet_locator && (
          <Link className="registry-primary-link" to={`/registry/dogs/${dogId}/chat`}>
            Get help finding a vet
          </Link>
        )}
        {summary.escalation.show_rescue_guidance && (
          <Link
            className="registry-secondary-link"
            to={`/report?workflow=existing&code=${encodeURIComponent(summary.dog.public_code)}`}
          >
            Contact a rescue team
          </Link>
        )}
        <button className="registry-secondary-link" type="button" onClick={() => void copySummary()}>
          {copied ? "Summary copied" : "Copy care summary"}
        </button>
      </div>
      {copyError && <p className="registry-help" role="status">Copying is unavailable here. Select the summary text manually or use the report action above.</p>}
      <p className="registry-disclaimer">{summary.disclaimer}</p>
    </section>
  );
}
