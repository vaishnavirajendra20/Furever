import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";

const publicLinks = [
  { to: "/registry", label: "Find a street dog", icon: "⌕" },
  { to: "/report", label: "Add a sighting", icon: "＋" },
  { to: "/found-report", label: "Report found dog", icon: "♥" },
];

type SessionKind = "owner" | "veterinarian" | null;

function sessionKind(): SessionKind {
  try {
    const active = window.localStorage.getItem("furever-active-account");
    if (active === "owner" && window.localStorage.getItem("furever-owner-token")) return "owner";
    if (active === "veterinarian" && window.localStorage.getItem("furever-veterinarian-token")) return "veterinarian";
    if (window.localStorage.getItem("furever-owner-token")) return "owner";
    if (window.localStorage.getItem("furever-veterinarian-token")) return "veterinarian";
  } catch { /* localStorage may be unavailable; show the public nav safely. */ }
  return null;
}

export function MainNav() {
  const location = useLocation();
  const navigate = useNavigate();
  const [menu, setMenu] = useState({ open: false, location: "" });
  const [, setSessionVersion] = useState(0);
  const account = sessionKind();
  const locationKey = location.pathname + location.search;
  const open = menu.open && menu.location === locationKey;
  const setOpen = (next: boolean) => setMenu({ open: next, location: locationKey });
  useEffect(() => {
    const refresh = () => setSessionVersion((value) => value + 1);
    window.addEventListener("storage", refresh);
    return () => window.removeEventListener("storage", refresh);
  }, []);

  function logout() {
    if (account === "owner") window.localStorage.removeItem("furever-owner-token");
    if (account === "veterinarian") {
      window.localStorage.removeItem("furever-veterinarian-token");
      window.localStorage.removeItem("furever-veterinarian-session");
    }
    window.localStorage.removeItem("furever-active-account");
    setSessionVersion((value) => value + 1);
    setOpen(false);
    navigate("/registry");
  }

  const links = account === "owner"
    ? [...publicLinks, { to: "/my-dogs", label: "My Dogs", icon: "🐾" }]
    : account === "veterinarian"
      ? [...publicLinks, { to: "/veterinarian-portal", label: "Veterinarian workspace", icon: "✚" }]
      : [...publicLinks, { to: "/login", label: "Sign in", icon: "→" }];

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
          {links.map(({ to, label, icon }) => (
            <NavLink key={to} to={to} end={to === "/registry"} className={({ isActive }) => `main-nav-link${isActive ? " is-active" : ""}`} onClick={() => setOpen(false)}>
              <span className="main-nav-link-icon" aria-hidden="true">{icon}</span>
              {label}
            </NavLink>
          ))}
          {account && <button className="main-nav-link main-nav-logout" type="button" onClick={logout}>Log out</button>}
          </div>
        </nav>
      </div>
    </header>
  );
}
