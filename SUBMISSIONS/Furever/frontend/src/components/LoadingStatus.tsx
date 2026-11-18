import { useEffect, useState } from "react";

/** Delayed, indeterminate feedback tied to a real request; never delays the request. */
export function LoadingStatus({ active, title, detail, variant = "panel" }: {
  active: boolean;
  title: string;
  detail?: string;
  variant?: "panel" | "inline";
}) {
  if (!active) return null;
  return <ActiveLoadingStatus title={title} detail={detail} variant={variant} />;
}

function ActiveLoadingStatus({ title, detail, variant }: {
  title: string;
  detail?: string;
  variant: "panel" | "inline";
}) {
  const visible = true;
  const [longWait, setLongWait] = useState(false);

  useEffect(() => {
    // Show feedback immediately. A real request should never look like a dead button
    // while the user waits for the delayed indicator threshold.
    const longTimer = window.setTimeout(() => setLongWait(true), 8000);
    return () => window.clearTimeout(longTimer);
  }, []);

  if (!visible) return null;
  return (
    <div className={`loading-status loading-status-${variant}`} role="status" aria-live="polite" aria-atomic="true">
      <span className="loading-status-indicator" aria-hidden="true"><i /><i /><i /></span>
      <span className="loading-status-copy">
        <strong>{title}</strong>
        {detail && <span>{detail}</span>}
        {variant === "panel" && <span className="loading-status-track" aria-hidden="true"><span /></span>}
        {longWait && <span>Still working — this is taking longer than expected. Please keep this page open; if it does not finish, try again.</span>}
      </span>
    </div>
  );
}
