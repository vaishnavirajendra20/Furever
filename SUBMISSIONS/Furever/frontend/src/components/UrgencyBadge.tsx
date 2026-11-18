import type { UrgencyLevel } from "../lib/triageApi";

/**
 * The urgency indicator. UI_SPEC.md section 3.3 - exact wording, and colour is never the
 * only signal: every level carries an icon and this exact text label too.
 */
const META: Record<UrgencyLevel, { label: string; className: string }> = {
  emergency_now: { label: "Emergency — go now", className: "urgency-emergency" },
  urgent_24h: { label: "Urgent — within 24 hours", className: "urgency-urgent" },
  soon_routine: { label: "Book a routine appointment", className: "urgency-soon" },
  monitor_at_home: { label: "Monitor at home", className: "urgency-monitor" },
};

function UrgencyIcon({ level }: { level: UrgencyLevel }) {
  if (level === "emergency_now") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M12 3.5 21.5 20h-19L12 3.5Z"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
        <path d="M12 10v4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <circle cx="12" cy="17" r="0.9" fill="currentColor" />
      </svg>
    );
  }
  if (level === "urgent_24h") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <circle cx="12" cy="12" r="8.5" stroke="currentColor" strokeWidth="1.8" />
        <path
          d="M12 7.5V12l3 2"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    );
  }
  if (level === "soon_routine") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <rect x="4" y="5" width="16" height="15" rx="2" stroke="currentColor" strokeWidth="1.8" />
        <path d="M4 9.5h16M8 3v3.5M16 3v3.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="8.5" stroke="currentColor" strokeWidth="1.8" />
      <path
        d="M8.5 12.3l2.3 2.3 4.7-5"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function UrgencyBadge({ level, sticky = false }: { level: UrgencyLevel; sticky?: boolean }) {
  const meta = META[level];
  return (
    <div
      className={`urgency-badge ${meta.className} ${sticky ? "urgency-badge-sticky" : ""}`}
      role="status"
    >
      <UrgencyIcon level={level} />
      <span>{meta.label}</span>
    </div>
  );
}
