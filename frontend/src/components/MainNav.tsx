import { useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";

const links = [
  { to: "/registry", label: "Registry" },
  { to: "/find-dog", label: "Identify a dog" },
  { to: "/report", label: "Add a sighting" },
  { to: "/found-report", label: "Report found dog" },
  { to: "/login", label: "Sign in" },
  { to: "/my-dogs", label: "My Dogs" },
  { to: "/veterinarian-portal", label: "Veterinarian workspace" },
  { to: "/triage", label: "Care assistant" },
];

export function MainNav() {
  const location = useLocation();
  const [menu, setMenu] = useState({ open: false, location: "" });
  const locationKey = location.pathname + location.search;
  const open = menu.open && menu.location === locationKey;
  const setOpen = (next: boolean) => setMenu({ open: next, location: locationKey });

  return (
    <header className="main-nav-shell">
      <div className="main-nav">
        <Link className="main-nav-brand" to="/registry" aria-label="Furever registry home">
          <span className="main-nav-mark" aria-hidden="true">✦</span>
          <span>Furever</span>
        </Link>
        <button
          className="main-nav-toggle"
          type="button"
          aria-expanded={open}
          aria-controls="main-navigation-links"
          aria-label={open ? "Close navigation menu" : "Open navigation menu"}
          onClick={() => setOpen(!open)}
          onKeyDown={(event) => { if (event.key === "Escape") setOpen(false); }}
        >
          <span aria-hidden="true">{open ? "×" : "☰"}</span>
          <span>Menu</span>
        </button>
        <nav id="main-navigation-links" className={`main-nav-links${open ? " is-open" : ""}`} aria-label="Main navigation" onKeyDown={(event) => {
          if (event.key === "Escape") {
            setOpen(false);
            document.querySelector<HTMLButtonElement>(".main-nav-toggle")?.focus();
          }
        }}>
          <div className="main-nav-links-inner">
          {links.map(({ to, label }) => (
            <NavLink key={to} to={to} end={to === "/registry"} className={({ isActive }) => `main-nav-link${isActive ? " is-active" : ""}`} onClick={() => setOpen(false)}>
              {label}
            </NavLink>
          ))}
          </div>
        </nav>
      </div>
    </header>
  );
}
