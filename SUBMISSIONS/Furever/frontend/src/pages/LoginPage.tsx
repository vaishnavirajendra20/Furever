import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import { StarBorder } from "../components/StarBorder";
import { LoadingStatus } from "../components/LoadingStatus";
import { useAuth } from "../hooks/useAuth";
import { useTheme } from "../hooks/useTheme";
import { ApiError } from "../lib/api";

/** Sign-in is only used for authenticated registry review actions. */
export function LoginPage() {
  const { status, login } = useAuth();
  const { theme } = useTheme();
  const navigate = useNavigate();
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (status === "authenticated") return <Navigate to="/registry" replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(loginId.trim(), password);
      navigate("/registry");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const starColor = theme === "dark" ? "#ffffff" : "#5a3a1a";

  return (
    <div className="auth-screen">
      <div className="card auth-card">
        <div className="flow-text">
          <p className="eyebrow">Furever community registry</p>
          <h1 className="flow-heading">Sign in to review</h1>
          <p className="muted">
            Sign in only when you need to confirm, dispute, or escalate a shared health
            observation. Anyone can identify a dog or add a sighting without signing in.
          </p>
        </div>

        <form onSubmit={(event) => void submit(event)} className="auth-form">
          <label className="field">
            <span className="field-label">Login ID</span>
            <input
              className="field-input"
              value={loginId}
              onChange={(event) => setLoginId(event.target.value)}
              autoComplete="username"
              minLength={3}
              required
            />
          </label>

          <label className="field">
            <span className="field-label">Password</span>
            <input
              className="field-input"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
              minLength={8}
              required
            />
          </label>

          {error && <p className="auth-error" role="alert">{error}</p>}

          <LoadingStatus active={busy} title="Signing you in" detail="Checking your review account and preparing the registry." />

          <div className="flow-actions">
            <StarBorder type="submit" color={starColor} disabled={busy}>
              {busy ? "Signing in…" : "Sign in"}
            </StarBorder>
            <button type="button" className="btn btn-secondary" onClick={() => navigate("/registry")}>
              Back to registry
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
