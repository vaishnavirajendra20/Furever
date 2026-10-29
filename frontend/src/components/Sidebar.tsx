import { NavLink, useLocation } from "react-router-dom";
import type { ReactNode } from "react";

import { useAuth } from "../hooks/useAuth";
import { useTheme } from "../hooks/useTheme";
import { ThemeToggle } from "./ThemeToggle";

/**
 * Persistent left navigation (PillNav-style): glass surface, pill hover/fill, a small dot
 * indicator for the active section, brand at the top, sign-out and theme toggle at the
 * bottom. Collapses to a slide-over on small screens.
 *
 * The sections reflect what the application actually has: Dog Profile, AI Assist, Medical
 * History and Current Medication. The automated breed-identification flow is gone, so it
 * is deliberately absent here.
 */
export function Sidebar() {
  const { status, dog, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const signedIn = status === "authenticated" && dog !== null;

  return (
    <aside className="sidebar" aria-label="Main navigation">
      <NavLink to="/profile" className="sidebar-brand">
        <span className="sidebar-brand-mark" aria-hidden="true">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <path
              d="M12 3c.9 1.6.8 2.8.1 3.9-.6.9-1.6 1.4-2.6 1.3-.2-1.2.2-2.2 1-3 .8-.8 1.6-1.3 1.5-2.2Z"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinejoin="round"
            />
            <path
              d="M4.5 12.5c.4 2.1 1.9 3.4 4.2 3.6 1 .1 1.8-.3 2.5-.9.4 1.9 1.8 3 3.9 3.2 2.3.2 4.1-.9 4.8-3"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <path
              d="M4 20c.4-1.6 1.4-2.6 2.8-3 .9 2.1 2.3 3.2 4.2 3.2s3.3-1.1 4.2-3.2c1.4.4 2.4 1.4 2.8 3"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </span>
        <span className="sidebar-brand-text">
          Dog Health
          <span className="sidebar-brand-sub">Vet Support</span>
        </span>
      </NavLink>

      {signedIn ? (
        <>
          <nav className="sidebar-nav">
            <SidebarLink to="/profile" label="Dog Profile" icon={<ProfileIcon />} />
            <SidebarLink
              to="/assist"
              label="AI Assist"
              icon={<AssistIcon />}
              match={(path) =>
                path === "/assist" || path === "/triage" || path.startsWith("/assist/")
              }
            />
            <SidebarLink
              to="/history"
              label="Medical History"
              icon={<HistoryIcon />}
              match={(path) => path.startsWith("/history") || path.startsWith("/scans")}
            />
            <SidebarLink
              to="/medication"
              label="Current Medication"
              icon={<MedicationIcon />}
              match={(path) => path.startsWith("/medication")}
            />
            <SidebarLink to="/registry" label="Community Registry" icon={<RegistryIcon />} />
          </nav>

          <div className="sidebar-footer">
            <div className="sidebar-dog" title={dog.name}>
              <span className="sidebar-dog-avatar" aria-hidden="true">
                {dog.name.charAt(0).toUpperCase()}
              </span>
              <span className="sidebar-dog-name">{dog.name}</span>
            </div>
            <div className="sidebar-controls">
              <button type="button" className="sidebar-action" onClick={logout}>
                <SignOutIcon />
                <span>Sign out</span>
              </button>
              <ThemeToggle theme={theme} onToggle={toggleTheme} />
            </div>
          </div>
        </>
      ) : (
        <nav className="sidebar-nav">
          <SidebarLink to="/login" label="Sign in" icon={<SignOutIcon />} />
        </nav>
      )}
    </aside>
  );
}

function SidebarLink({
  to,
  label,
  icon,
  match,
}: {
  to: string;
  label: string;
  icon: ReactNode;
  match?: (path: string) => boolean;
}) {
  const location = useLocation();
  const active = match
    ? match(location.pathname)
    : location.pathname === to || location.pathname.startsWith(`${to}/`);

  return (
    <NavLink to={to} className={`sidebar-link${active ? " sidebar-link-active" : ""}`}>
      <span className="sidebar-link-icon" aria-hidden="true">
        {icon}
      </span>
      <span className="sidebar-link-label">{label}</span>
      <span className="sidebar-link-dot" aria-hidden="true" />
    </NavLink>
  );
}

function ProfileIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="8" r="3.4" stroke="currentColor" strokeWidth="1.6" />
      <path
        d="M5.5 19c.6-3 2.9-4.5 6.5-4.5s5.9 1.5 6.5 4.5"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
    </svg>
  );
}

function AssistIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 3.5 13.7 9l5.3 1.3-5.3 1.3L12 17l-1.7-5.4L5 10.3 10.3 9 12 3.5Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path
        d="M18.5 15.5 19.2 18l2.3.6-2.3.6-.7 2.5-.7-2.5-2.3-.6 2.3-.6.7-2.5Z"
        fill="currentColor"
        stroke="none"
      />
    </svg>
  );
}

function HistoryIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M4 7h16M7 4h10a1 1 0 0 1 1 1v15H6V5a1 1 0 0 1 1-1Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path d="M9 11h6M9 15h4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function MedicationIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M10 4h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1Z"
        stroke="currentColor"
        strokeWidth="1.5"
      />
      <path d="M9.5 9h5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function RegistryIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="8" stroke="currentColor" strokeWidth="1.5" />
      <path d="M8 12h8M12 8v8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function SignOutIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M14 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1v-3"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <path
        d="M10 12h10m0 0-3-3m3 3-3 3"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
