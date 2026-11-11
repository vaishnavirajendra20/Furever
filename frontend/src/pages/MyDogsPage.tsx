import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { ApiError } from "../lib/api";
import { ownersApi, type PrivateDogProfile } from "../lib/ownersApi";

const OWNER_TOKEN = "furever-owner-token";

export function MyDogsPage() {
  const [token, setToken] = useState(() => localStorage.getItem(OWNER_TOKEN));
  const [dogs, setDogs] = useState<PrivateDogProfile[]>([]);
  const [name, setName] = useState("");
  const [birthday, setBirthday] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    ownersApi.listDogs(token)
      .then((items) => { if (!cancelled) setDogs(items); })
      .catch((err) => { if (!cancelled) setMessage(err instanceof ApiError ? err.message : "Private dogs could not be loaded."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [token]);

  if (!token) return <Navigate to="/owner-login" replace />;
  const ownerToken = token;

  async function addDog(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return;
    setBusy(true); setMessage("");
    try { const dog = await ownersApi.createDog(ownerToken, { name: name.trim(), date_of_birth: birthday || undefined }); setDogs((current) => [...current, dog]); setName(""); setBirthday(""); }
    catch (err) { setMessage(err instanceof ApiError ? err.message : "The private dog could not be created."); }
    finally { setBusy(false); }
  }

  async function archive(dog: PrivateDogProfile) {
    if (!window.confirm(`Archive ${dog.name}?`)) return;
    try { await ownersApi.archiveDog(ownerToken, dog.id); setDogs((current) => current.filter((item) => item.id !== dog.id)); }
    catch (err) { setMessage(err instanceof ApiError ? err.message : "The private dog could not be archived."); }
  }

  return <div className="registry-page"><header className="registry-heading"><div className="registry-heading-copy"><p className="eyebrow">Private owner area</p><h1>My Dogs</h1><p>Each dog has a separate private profile. These profiles are not street-dog registry identities.</p></div><button className="btn btn-secondary" type="button" onClick={() => { localStorage.removeItem(OWNER_TOKEN); setToken(null); }}>Sign out</button></header>
    <LoadingStatus active={loading} title="Loading your private dogs" detail="Preparing your owner area and dog profiles." />
    <section className="registry-tool-card private-dog-add-card"><h2>Add a private dog</h2><form className="private-dog-add-form" onSubmit={(event) => void addDog(event)}><label className="field"><span className="field-label">Dog name</span><input className="field-input" id="private-dog-name" value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. Luna" required /></label><label className="field"><span className="field-label">Birthday <span className="muted">(optional)</span></span><input className="field-input" type="date" value={birthday} onChange={(event) => setBirthday(event.target.value)} /></label><button className="btn btn-primary" type="submit" disabled={busy}>{busy ? "Saving…" : "Add dog"}</button></form><LoadingStatus active={busy} title="Saving private dog" detail="Creating the separate profile now." variant="inline" /></section>
    {message && <p className="registry-message" role="alert">{message}</p>}
    <section className="registry-results" aria-label="Your private dogs">{dogs.length === 0 ? <p className="registry-empty">You have no private dog profiles yet.</p> : dogs.map((dog) => <article className="registry-result-card" key={dog.id}><strong>{dog.name}</strong><span>{dog.breed || "Breed not recorded"}</span><div className="flow-actions"><Link className="registry-secondary-link" to={`/my-dogs/${dog.id}`}>Open profile</Link><button className="btn btn-secondary" type="button" onClick={() => void archive(dog)}>Archive</button></div></article>)}</section>
  </div>;
}
