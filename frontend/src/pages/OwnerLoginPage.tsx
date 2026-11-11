import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { ApiError } from "../lib/api";
import { ownersApi } from "../lib/ownersApi";

const OWNER_TOKEN = "furever-owner-token";

export function OwnerLoginPage() {
  const navigate = useNavigate();
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [registering, setRegistering] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = registering
        ? await ownersApi.register(loginId.trim(), password, displayName.trim() || undefined)
        : await ownersApi.login(loginId.trim(), password);
      localStorage.setItem(OWNER_TOKEN, result.token);
      navigate("/my-dogs");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The owner account request failed. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="auth-screen"><section className="card auth-card">
    <p className="eyebrow">Private pet profiles</p>
    <h1 className="flow-heading">{registering ? "Create your owner account" : "Sign in to My Dogs"}</h1>
    <p className="muted">Your private dogs stay separate from the shared street-dog registry.</p>
    <form className="auth-form" onSubmit={(event) => void submit(event)}>
      {registering && <label className="field"><span className="field-label">Your name (optional)</span><input className="field-input" value={displayName} onChange={(event) => setDisplayName(event.target.value)} /></label>}
      <label className="field"><span className="field-label">Owner login</span><input className="field-input" required minLength={3} value={loginId} onChange={(event) => setLoginId(event.target.value)} autoComplete="username" /></label>
      <label className="field"><span className="field-label">Password</span><input className="field-input" required minLength={8} type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={registering ? "new-password" : "current-password"} /></label>
      {error && <p className="auth-error" role="alert">{error}</p>}
      <LoadingStatus
        active={busy}
        title={registering ? "Creating your owner account" : "Signing you in"}
        detail="Checking your account and preparing your private dog area."
      />
      <button className="btn btn-primary" type="submit" disabled={busy}>{busy ? "Working…" : registering ? "Create account" : "Sign in"}</button>
    </form>
    <button className="btn btn-secondary auth-switch" type="button" onClick={() => { setRegistering(!registering); setError(""); }}>{registering ? "I already have an account" : "Create a new owner account"}</button>
  </section></div>;
}
