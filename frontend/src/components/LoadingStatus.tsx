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
  const [visible, setVisible] = useState(false);
  const [longWait, setLongWait] = useState(false);

  useEffect(() => {
    const showTimer = window.setTimeout(() => setVisible(true), 400);
    const longTimer = window.setTimeout(() => setLongWait(true), 12000);
    return () => {
      window.clearTimeout(showTimer);
      window.clearTimeout(longTimer);
    };
  }, []);

  if (!visible) return null;
  return (
    <div className={`loading-status loading-status-${variant}`} role="status" aria-live="polite" aria-atomic="true">
      <span className="loading-status-indicator" aria-hidden="true"><i /><i /><i /></span>
      <span className="loading-status-copy">
        <strong>{title}</strong>
        {detail && <span>{detail}</span>}
        {variant === "panel" && <span className="loading-status-track" aria-hidden="true"><span /></span>}
        {longWait && <span>This is taking longer than expected. Please keep this page open.</span>}
      </span>
    </div>
  );
}
