import { useEffect, useState, type FormEvent } from "react";

import { ApiError } from "../lib/api";
import { LoadingStatus } from "../components/LoadingStatus";
import { privateVeterinariansApi, type GrantedPet, type VeterinarianAssistantCheck, type VeterinarianRecord, type VeterinarianSession } from "../lib/privateVeterinariansApi";

const STORAGE_KEY = "furever-veterinarian-token";
const localDateTime = () => { const value = new Date(); value.setMinutes(value.getMinutes() - value.getTimezoneOffset()); return value.toISOString().slice(0, 16); };

export function PrivateVeterinarianPage() {
  const [token, setToken] = useState(() => localStorage.getItem(STORAGE_KEY) ?? "");
  const [registering, setRegistering] = useState(false);
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [clinic, setClinic] = useState("");
  const [registrationId, setRegistrationId] = useState("");
  const [session, setSession] = useState<VeterinarianSession | null>(() => { try { const saved = localStorage.getItem("furever-veterinarian-session"); return saved ? JSON.parse(saved) as VeterinarianSession : null; } catch { return null; } });
  const [pets, setPets] = useState<GrantedPet[]>([]);
  const [records, setRecords] = useState<Record<string, VeterinarianRecord[]>>({});
  const [assistantHistory, setAssistantHistory] = useState<Record<string, VeterinarianAssistantCheck[]>>({});
  const [visitAt, setVisitAt] = useState(localDateTime);
  const [summary, setSummary] = useState("");
  const [treatment, setTreatment] = useState("");
  const [followUp, setFollowUp] = useState("");
  const [busyPet, setBusyPet] = useState("");
  const [busy, setBusy] = useState(false);
  const [workspaceLoading, setWorkspaceLoading] = useState(Boolean(token));
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    void privateVeterinariansApi.pets(token).then((items) => {
      if (cancelled) return;
      setPets(items); setWorkspaceLoading(false);
      void Promise.all(items.map(async (pet) => [pet.id, await Promise.all([privateVeterinariansApi.records(token, pet.id), privateVeterinariansApi.assistantHistory(token, pet.id)])] as const))
        .then((entries) => { if (!cancelled) { setRecords(Object.fromEntries(entries.map(([id, [petRecords]]) => [id, petRecords]))); setAssistantHistory(Object.fromEntries(entries.map(([id, [, checks]]) => [id, checks]))); } })
        .catch((err: unknown) => { if (!cancelled) setError(err instanceof ApiError ? err.message : "Shared records could not be loaded."); });
    }).catch((err: unknown) => { if (!cancelled) { setError(err instanceof ApiError ? err.message : "Your veterinarian access could not be loaded."); setToken(""); localStorage.removeItem(STORAGE_KEY); localStorage.removeItem("furever-veterinarian-session"); setSession(null); setWorkspaceLoading(false); } });
    return () => { cancelled = true; };
  }, [token]);

  async function authenticate(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const result = registering
        ? await privateVeterinariansApi.register({ login_id: loginId.trim(), password, full_name: fullName.trim(), clinic_name: clinic.trim() || undefined, registration_id: registrationId.trim() || undefined })
        : await privateVeterinariansApi.login({ login_id: loginId.trim(), password });
      localStorage.setItem(STORAGE_KEY, result.token); localStorage.setItem("furever-veterinarian-session", JSON.stringify(result)); localStorage.setItem("furever-active-account", "veterinarian"); setSession(result); setWorkspaceLoading(true); setToken(result.token); setMessage(registering ? "Veterinarian account created. Share your login ID with a pet owner so they can grant access." : "Signed in. Only pets shared with this account are shown.");
    } catch (err) { setError(err instanceof ApiError ? err.message : "Sign in could not be completed. Please retry."); }
    finally { setBusy(false); }
  }

  async function addReport(event: FormEvent, pet: GrantedPet) {
    event.preventDefault(); if (busyPet) return;
    setBusyPet(pet.id); setError(""); setMessage("");
    try {
      await privateVeterinariansApi.addReport(token, pet.id, { visit_at: new Date(visitAt).toISOString(), original_text: summary.trim(), treatment: treatment.trim() || undefined, follow_up: followUp.trim() || undefined });
      const updated = await privateVeterinariansApi.records(token, pet.id);
      setRecords((current) => ({ ...current, [pet.id]: updated }));
      setSummary(""); setTreatment(""); setFollowUp(""); setMessage(`Report saved to ${pet.name}'s private timeline.`);
    } catch (err) { setError(err instanceof ApiError ? err.message : "The report could not be saved. Please retry."); }
    finally { setBusyPet(""); }
  }

  function signOut() { localStorage.removeItem(STORAGE_KEY); localStorage.removeItem("furever-veterinarian-session"); localStorage.removeItem("furever-active-account"); setToken(""); setSession(null); setPets([]); setRecords({}); setAssistantHistory({}); setMessage("Signed out."); }

  return <div className="registry-page private-veterinarian-page">
    <header><p className="eyebrow">Pet Dogs access</p><h1>Veterinarian workspace</h1><p className="muted">Reports are available only for pets whose owner has granted this veterinarian account access. Owner notes remain labeled as owner-entered.</p></header>
    {message && <p className="registry-message" role="status">{message}</p>}{error && <p className="registry-error" role="alert">{error}</p>}
    {!token ? <section className="registry-tool-card"><h2>{registering ? "Create veterinarian account" : "Veterinarian sign in"}</h2><form className="auth-form" onSubmit={(event) => void authenticate(event)}><label className="field"><span className="field-label">Login ID</span><input className="field-input" value={loginId} onChange={(event) => setLoginId(event.target.value)} required minLength={3} maxLength={64} autoComplete="username" /></label><label className="field"><span className="field-label">Password</span><input className="field-input" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={8} maxLength={128} autoComplete={registering ? "new-password" : "current-password"} /></label>{registering && <><label className="field"><span className="field-label">Full name</span><input className="field-input" value={fullName} onChange={(event) => setFullName(event.target.value)} required maxLength={160} /></label><label className="field"><span className="field-label">Clinic name <span className="muted">(optional)</span></span><input className="field-input" value={clinic} onChange={(event) => setClinic(event.target.value)} maxLength={160} /></label><label className="field"><span className="field-label">Professional registration ID <span className="muted">(optional)</span></span><input className="field-input" value={registrationId} onChange={(event) => setRegistrationId(event.target.value)} maxLength={120} /></label><p className="muted">Professional identity is unverified until a separate verification process is completed. Reports will be labeled accordingly.</p></>}<button className="btn btn-primary" type="submit" disabled={busy}>{busy ? "Please waitâ€¦" : registering ? "Create account" : "Sign in"}</button></form><button className="btn btn-secondary" type="button" onClick={() => setRegistering((value) => !value)}>{registering ? "I already have an account" : "Create a veterinarian account"}</button></section> : <><div className="private-vet-session"><p>Signed in as <strong>{session?.full_name ?? loginId}</strong> Â· identity {session?.identity_verification_status ?? "unverified"}</p><button className="btn btn-secondary" type="button" onClick={signOut}>Sign out</button></div>{workspaceLoading ? <LoadingStatus active title="Loading shared pet records" detail="Checking which Pet Dogs have granted this account access." /> : pets.length === 0 ? <section className="registry-tool-card"><h2>No shared pets yet</h2><p>Ask the owner to grant access using your veterinarian login ID: <strong>{session?.login_id ?? loginId}</strong>.</p></section> : pets.map((pet) => <section className="registry-tool-card private-vet-pet" key={pet.id}><h2>{pet.name}</h2><p className="muted">Owner-granted access Â· granted {new Date(pet.granted_at).toLocaleDateString()}</p><h3>Private veterinary history</h3>{records[pet.id]?.length ? records[pet.id].map((item) => <article className="registry-list-item" key={item.id}><strong>{item.record_type === "owner_visit_summary" ? "Owner visit summary" : "Veterinary report"}</strong><p>{item.original_text}</p>{item.treatment && <p><b>Treatment recorded:</b> {item.treatment}</p>}{item.follow_up && <p><b>Follow-up:</b> {item.follow_up}</p>}<small>{new Date(item.visit_at).toLocaleString()} Â· {item.author_role}{item.author_name ? `: ${item.author_name}` : ""} Â· {item.source.replaceAll("_", " ")} Â· {item.verification_status.replaceAll("_", " ")}</small></article>) : <p className="registry-empty">No veterinary records have been shared yet.</p>}<h3>AI assistant history</h3>{assistantHistory[pet.id]?.length ? assistantHistory[pet.id].map((check) => <article className="registry-list-item" key={check.id}><strong>AI observation — {check.urgency.replaceAll("_", " ")}</strong><p>{check.present_symptoms.length ? `Reported signs: ${check.present_symptoms.join(", ")}` : "No symptoms recorded."}</p>{check.triggered_red_flags.length > 0 && <p><b>Urgent signs:</b> {check.triggered_red_flags.join(", ")}</p>}{check.possible_explanations.length > 0 && <p><b>Possible explanations (not diagnoses):</b> {check.possible_explanations.map((item) => item.label).join(", ")}</p>}{check.recommended_next_steps.length > 0 && <p><b>Suggested next steps:</b> {check.recommended_next_steps.join(" ")}</p>}{check.what_to_monitor.length > 0 && <p><b>Monitor:</b> {check.what_to_monitor.join(" ")}</p>}<small>{new Date(check.created_at).toLocaleString()} · {check.source.replaceAll("_", " ")} · {check.verification_status.replaceAll("_", " ")}</small></article>) : <p className="registry-empty">No saved assistant checks for this pet.</p>}<h3>Add veterinary report</h3><form className="auth-form" onSubmit={(event) => void addReport(event, pet)}><label className="field"><span className="field-label">Visit date and time</span><input className="field-input" type="datetime-local" value={visitAt} onChange={(event) => setVisitAt(event.target.value)} required /></label><label className="field"><span className="field-label">Report summary</span><textarea className="field-input" value={summary} onChange={(event) => setSummary(event.target.value)} maxLength={5000} required /></label><label className="field"><span className="field-label">Treatment or medication given</span><textarea className="field-input" value={treatment} onChange={(event) => setTreatment(event.target.value)} maxLength={3000} /></label><label className="field"><span className="field-label">Follow-up guidance</span><textarea className="field-input" value={followUp} onChange={(event) => setFollowUp(event.target.value)} maxLength={3000} /></label><button className="btn btn-primary" type="submit" disabled={busyPet === pet.id}>{busyPet === pet.id ? "Saving reportâ€¦" : "Save veterinary report"}</button></form></section>)}</>}
  </div>;
}
