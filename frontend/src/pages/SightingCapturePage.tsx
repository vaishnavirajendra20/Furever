import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { RegistryJourney } from "../components/RegistryJourney";
import { ApiError, request } from "../lib/api";
import { prepareForUpload } from "../lib/downscale";
import { enqueueSighting, listQueuedSightings, removeQueuedSighting } from "../lib/offlineQueue";

export function SightingCapturePage() {
  const [params] = useSearchParams();
  const [file, setFile] = useState<File | null>(null);
  const [workflow, setWorkflow] = useState(params.get("workflow") === "existing" || params.has("code") ? "existing" : "new");
  const [code, setCode] = useState(params.get("code") ?? "");
  const [neighbourhood, setNeighbourhood] = useState("");
  const [consent, setConsent] = useState(false);
  const [message, setMessage] = useState("");
  const [suggestedDog, setSuggestedDog] = useState<{ dog_id: string; public_code: string } | null>(null);
  const [savedCode, setSavedCode] = useState("");
  const [saving, setSaving] = useState(false);
  const [queuedCount, setQueuedCount] = useState(0);

  const sendSighting = async (item: {
    file: Blob;
    filename: string;
    workflow: "new" | "existing";
    code: string;
    neighbourhood: string;
    consent: boolean;
  }) => {
    const body = new FormData();
    body.append("file", item.file, item.filename);
    body.append("workflow", item.workflow);
    if (item.workflow === "existing") body.append("public_code", item.code);
    if (item.neighbourhood) body.append("location_label", item.neighbourhood);
    body.append("location_consent", String(item.consent));
    return request<{ state?: string; message?: string; public_code?: string; candidates?: { dog_id: string; public_code: string }[] }>("/registry/sightings", { method: "POST", body });
  };

  const flushQueue = async () => {
    if (!navigator.onLine) return;
    const queued = await listQueuedSightings().catch(() => []);
    setQueuedCount(queued.length);
    for (const item of queued) {
      try {
        await sendSighting(item);
        await removeQueuedSighting(item.id);
      } catch {
        break;
      }
    }
    setQueuedCount((await listQueuedSightings().catch(() => [])).length);
  };

  useEffect(() => {
    const initialFlush = window.setTimeout(() => void flushQueue(), 0);
    window.addEventListener("online", flushQueue);
    return () => {
      window.clearTimeout(initialFlush);
      window.removeEventListener("online", flushQueue);
    };
  }, []);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!file) {
      setSavedCode("");
      return setMessage("Choose a photo first.");
    }
    const prepared = await prepareForUpload(file);
    const item = { file: prepared.blob, filename: prepared.filename, workflow: workflow as "new" | "existing", code, neighbourhood, consent };
    if (!navigator.onLine) {
      try {
        await enqueueSighting(item);
        setQueuedCount((count) => count + 1);
        setMessage("You are offline. The photo is safely queued on this device and will retry when you reconnect.");
      } catch {
        setMessage("You are offline and this browser could not save the photo queue. Keep the photo and try again when connected.");
      }
      return;
    }
    setSaving(true);
    setMessage("");
    setSavedCode("");
    setSuggestedDog(null);
    try {
      const data = await sendSighting(item);
      if (data.state === "existing_match") {
        setSavedCode("");
        setSuggestedDog(data.candidates?.[0] ?? null);
        setMessage(data.message ?? "This photo may already belong to a registered dog.");
        return;
      }
      setSavedCode(data.public_code ?? "");
      setMessage("Sighting saved successfully. The photo and its identity evidence are now part of the care passport.");
    } catch (error: unknown) {
      setMessage(error instanceof ApiError ? error.message : "Could not save the sighting. Please try again.");
    } finally {
      setSaving(false);
    }
  };
  return <div className="capture-page">
    <section className="capture-card">
      <RegistryJourney active="register" />
      <p className="eyebrow">Furever community registry</p><h1>Register a street dog</h1>
      <p className="capture-intro">Add one clear photo to create or update a shared care passport. The same photo can be searched again later; repeat checks are allowed.</p>
      <form onSubmit={submit} aria-label="Register a street-dog sighting">
        <label className="capture-field">Dog photo
          <span className="file-picker"><input id="capture-photo" type="file" accept="image/jpeg,image/png,image/webp,image/heic" capture="environment" aria-describedby="capture-photo-help" onChange={e => setFile(e.target.files?.[0] ?? null)} /><span>{file ? file.name : "Choose a clear dog photo"}</span></span>
          <small id="capture-photo-help">Use a well-lit photo where the dog is visible. Original metadata is not retained.</small>
        </label>
        <fieldset><legend>Is this a new dog or one already registered?</legend><label><input type="radio" checked={workflow === "new"} onChange={() => setWorkflow("new")} /> <span><strong>New dog</strong><small>Create a new care passport</small></span></label><label><input type="radio" checked={workflow === "existing"} onChange={() => setWorkflow("existing")} /> <span><strong>Existing dog</strong><small>Add another sighting to its passport</small></span></label></fieldset>
        {workflow === "existing" && <label className="capture-field">Registry code<input value={code} onChange={e => setCode(e.target.value)} placeholder="FD-AB12CD34" /></label>}
        <label className="capture-field">Neighbourhood <span className="optional">optional</span><input value={neighbourhood} onChange={e => setNeighbourhood(e.target.value)} placeholder="Area or landmark" /><small>Only an approximate label is stored.</small></label>
        <label className="consent"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> <span>I consent to storing an approximate location, not my precise GPS.<small>Leave this off if you do not want to share a neighbourhood.</small></span></label>
        <button type="submit" disabled={saving || (workflow === "existing" && !code.trim())} aria-busy={saving}>{saving ? "Saving sighting…" : workflow === "new" ? "Register dog" : "Add sighting"}</button>
      </form>
      {message && <p className={`capture-message ${savedCode ? "capture-success" : ""}`} role={savedCode ? "status" : "alert"}>{message}</p>}
      {queuedCount > 0 && <p className="registry-help" role="status">{queuedCount} sighting {queuedCount === 1 ? "is" : "are"} queued on this device and will retry when online.</p>}
      {suggestedDog && <div className="registry-code-panel"><span>Suggested existing passport</span><strong>{suggestedDog.public_code}</strong><Link className="registry-inline-link" to={`/report?workflow=existing&code=${suggestedDog.public_code}`}>Use this passport</Link></div>}
      {savedCode && <div className="registry-code-panel"><span>Your registry code</span><strong>{savedCode}</strong><small>Save this code so others can find the same dog.</small><Link className="registry-inline-link" to="/registry">Open the shared registry</Link></div>}
    </section>
  </div>;
}
