import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";

import { ApiError } from "../lib/api";
import { ownersApi, type PrivateDogProfile } from "../lib/ownersApi";

const OWNER_TOKEN = "furever-owner-token";

export function MyDogsPage() {
  const [token, setToken] = useState(() => localStorage.getItem(OWNER_TOKEN));
  const [dogs, setDogs] = useState<PrivateDogProfile[]>([]);
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    ownersApi.listDogs(token)
      .then((items) => { if (!cancelled) setDogs(items); })
      .catch((err) => { if (!cancelled) setMessage(err instanceof ApiError ? err.message : "Private dogs could not be loaded."); });
    return () => { cancelled = true; };
  }, [token]);

  if (!token) return <Navigate to="/owner-login" replace />;
  const ownerToken = token;

  async function addDog(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return;
    setBusy(true); setMessage("");
    try { const dog = await ownersApi.createDog(ownerToken, { name: name.trim() }); setDogs((current) => [...current, dog]); setName(""); }
    catch (err) { setMessage(err instanceof ApiError ? err.message : "The private dog could not be created."); }
    finally { setBusy(false); }
  }

  async function archive(dog: PrivateDogProfile) {
    if (!window.confirm(`Archive ${dog.name}?`)) return;
    try { await ownersApi.archiveDog(ownerToken, dog.id); setDogs((current) => current.filter((item) => item.id !== dog.id)); }
    catch (err) { setMessage(err instanceof ApiError ? err.message : "The private dog could not be archived."); }
  }

  return <div className="registry-page"><header className="registry-heading"><div className="registry-heading-copy"><p className="eyebrow">Private owner area</p><h1>My Dogs</h1><p>Each dog has a separate private profile. These profiles are not street-dog registry identities.</p></div><button className="btn btn-secondary" type="button" onClick={() => { localStorage.removeItem(OWNER_TOKEN); setToken(null); }}>Sign out</button></header>
    <section className="registry-tool-card"><h2>Add a private dog</h2><form className="registry-search-row" onSubmit={(event) => void addDog(event)}><label className="sr-only" htmlFor="private-dog-name">Dog name</label><input id="private-dog-name" value={name} onChange={(event) => setName(event.target.value)} placeholder="Dog name" required /><button type="submit" disabled={busy}>{busy ? "Saving…" : "Add dog"}</button></form></section>
    {message && <p className="registry-message" role="alert">{message}</p>}
    <section className="registry-results" aria-label="Your private dogs">{dogs.length === 0 ? <p className="registry-empty">You have no private dog profiles yet.</p> : dogs.map((dog) => <article className="registry-result-card" key={dog.id}><strong>{dog.name}</strong><span>{dog.breed || "Breed not recorded"}</span><div className="flow-actions"><Link className="registry-secondary-link" to={`/my-dogs/${dog.id}`}>Open profile</Link><button className="btn btn-secondary" type="button" onClick={() => void archive(dog)}>Archive</button></div></article>)}</section>
  </div>;
}
