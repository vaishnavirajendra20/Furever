import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { ApiError, api, subscribeToProgress } from "../lib/api";
import { prepareForUpload } from "../lib/downscale";
import { ownersApi, type PrivateDogProfile } from "../lib/ownersApi";

const OWNER_TOKEN = "furever-owner-token";

export function MyDogsPage() {
  const [token, setToken] = useState(() => localStorage.getItem(OWNER_TOKEN));
  const [dogs, setDogs] = useState<PrivateDogProfile[]>([]);
  const [name, setName] = useState("");
  const [birthday, setBirthday] = useState("");
  const [breed, setBreed] = useState("");
  const [sex, setSex] = useState("");
  const [weight, setWeight] = useState("");
  const [allergies, setAllergies] = useState("");
  const [medicalConditions, setMedicalConditions] = useState("");
  const [firstPhoto, setFirstPhoto] = useState<File | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    ownersApi.listDogs(token)
      .then((items) => { if (!cancelled) setDogs(items); })
      .catch((err) => { if (!cancelled) setMessage(err instanceof ApiError ? err.message : "Pet profiles could not be loaded."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [token]);

  if (!token) return <Navigate to="/login" replace />;
  const ownerToken = token;

  async function addDog(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return;
    setBusy(true); setMessage("");
    try {
      const dog = await ownersApi.createDog(ownerToken, { name: name.trim(), date_of_birth: birthday || undefined, breed: breed.trim() || undefined, sex: sex.trim() || undefined, weight_kg: weight ? Number(weight) : undefined, allergies: allergies.trim() || undefined, medical_conditions: medicalConditions.trim() || undefined });
      if (firstPhoto) {
        const prepared = await prepareForUpload(firstPhoto);
        const savedPhoto = await ownersApi.uploadPhoto(ownerToken, dog.id, prepared.blob, prepared.filename);
        const analysisId = await api.upload(prepared.blob, prepared.filename);
        const result = await new Promise<{ state: "complete" | "rejected" | "failed"; packet: Record<string, unknown> | null }>((resolve, reject) => {
          let stop = () => {};
          stop = subscribeToProgress(analysisId, () => {}, (state) => {
            if (state === "complete" || state === "rejected" || state === "failed") {
              void api.result(analysisId).then((analysis) => { stop(); resolve({ state, packet: analysis.packet as Record<string, unknown> | null }); }).catch(reject);
            }
          }, () => { stop(); reject(new Error("The first pet photo analysis could not be completed.")); });
        });
        await ownersApi.savePhotoAnalysis(ownerToken, dog.id, savedPhoto.id, { analysis_id: analysisId, state: result.state, packet: result.packet });
      }
      setDogs((current) => [...current, dog]); setName(""); setBirthday(""); setBreed(""); setSex(""); setWeight(""); setAllergies(""); setMedicalConditions(""); setFirstPhoto(null);
    }
    catch (err) { setMessage(err instanceof ApiError ? err.message : "The pet profile could not be created."); }
    finally { setBusy(false); }
  }

  async function archive(dog: PrivateDogProfile) {
    if (!window.confirm(`Archive ${dog.name}?`)) return;
    try { await ownersApi.archiveDog(ownerToken, dog.id); setDogs((current) => current.filter((item) => item.id !== dog.id)); }
    catch (err) { setMessage(err instanceof ApiError ? err.message : "The pet profile could not be archived."); }
  }

  return <div className="registry-page"><header className="registry-heading"><div className="registry-heading-copy"><p className="eyebrow">Pet Dogs</p><h1>My Dogs</h1><p>Each pet has a separate profile. Pet profiles are not street-dog registry identities.</p></div><div className="flow-actions"><Link className="btn btn-secondary" to="/registry">Registry</Link><button className="btn btn-secondary" type="button" onClick={() => { localStorage.removeItem(OWNER_TOKEN); localStorage.removeItem("furever-active-account"); setToken(null); }}>Sign out</button></div></header>
    <LoadingStatus active={loading} title="Loading your pet profiles" detail="Preparing your owner area and pet profiles." />
    <section className="registry-tool-card private-dog-add-card"><h2>Add a pet</h2><p className="muted">Create the profile once, then add photos and continue building the pet’s timeline.</p><form className="private-dog-add-form" onSubmit={(event) => void addDog(event)}><label className="field"><span className="field-label">Pet name</span><input className="field-input" id="private-dog-name" value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. Luna" required /></label><label className="field"><span className="field-label">Birthday <span className="muted">(optional)</span></span><input className="field-input" type="date" value={birthday} onChange={(event) => setBirthday(event.target.value)} /></label><label className="field"><span className="field-label">Breed <span className="muted">(optional)</span></span><input className="field-input" value={breed} onChange={(event) => setBreed(event.target.value)} placeholder="Known breed or mix" /></label><label className="field"><span className="field-label">Sex <span className="muted">(optional)</span></span><input className="field-input" value={sex} onChange={(event) => setSex(event.target.value)} placeholder="e.g. female" /></label><label className="field"><span className="field-label">Weight in kg <span className="muted">(optional)</span></span><input className="field-input" type="number" min="0" step="0.1" value={weight} onChange={(event) => setWeight(event.target.value)} /></label><label className="field private-dog-wide-field"><span className="field-label">Allergies <span className="muted">(optional)</span></span><textarea className="field-input" value={allergies} onChange={(event) => setAllergies(event.target.value)} placeholder="Known allergies or sensitivities" /></label><label className="field private-dog-wide-field"><span className="field-label">Medical details <span className="muted">(optional)</span></span><textarea className="field-input" value={medicalConditions} onChange={(event) => setMedicalConditions(event.target.value)} placeholder="Important health history" /></label><label className="field private-dog-wide-field"><span className="field-label">First photo <span className="muted">(optional)</span></span><input className="field-input" type="file" accept="image/*" capture="environment" onChange={(event) => setFirstPhoto(event.target.files?.[0] ?? null)} /><small className="muted">Take a photo directly on supported phones or choose one from your device.</small></label><button className="btn btn-primary private-dog-wide-field" type="submit" disabled={busy}>{busy ? "Saving…" : "Create pet profile"}</button></form><LoadingStatus active={busy} title={firstPhoto ? "Saving pet profile and first photo" : "Saving pet profile"} detail="Creating the separate profile now." variant="inline" /></section>
    {message && <p className="registry-message" role="alert">{message}</p>}
    <section className="registry-results" aria-label="Your pet profiles">{dogs.length === 0 ? <p className="registry-empty">You have no pet profiles yet.</p> : dogs.map((dog) => <article className="registry-result-card" key={dog.id}><strong>{dog.name}</strong><span>{dog.breed || "Breed not recorded yet"}{dog.date_of_birth ? ` · born ${dog.date_of_birth}` : ""}</span><div className="flow-actions"><Link className="registry-secondary-link" to={`/my-dogs/${dog.id}`}>Open pet profile</Link><Link className="registry-secondary-link" to={`/triage?privateDogId=${dog.id}`}>Ask AI Assistant</Link><button className="btn btn-secondary" type="button" onClick={() => void archive(dog)}>Archive</button></div></article>)}</section>
  </div>;
}
