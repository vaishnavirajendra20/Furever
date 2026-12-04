import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { PhotoCapture } from "../components/PhotoCapture";
import { ApiError, request } from "../lib/api";
import { prepareForUpload } from "../lib/downscale";
import { enqueueSighting, listQueuedSightings, removeQueuedSighting } from "../lib/offlineQueue";

export function SightingCapturePage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [file, setFile] = useState<File | null>(null);
  const [workflow, setWorkflow] = useState(params.get("workflow") === "existing" || params.has("code") ? "existing" : "new");
  const [code, setCode] = useState(params.get("code") ?? "");
  const [neighbourhood, setNeighbourhood] = useState("");
  const [consent, setConsent] = useState(false);
  const [message, setMessage] = useState("");
  const [suggestedDog, setSuggestedDog] = useState<{ dog_id: string; public_code: string } | null>(null);
  const [savedCode, setSavedCode] = useState("");
  const [savedDogId, setSavedDogId] = useState("");
  const [saving, setSaving] = useState(false);
  const submitting = useRef(false);
  const [queuedCount, setQueuedCount] = useState(0);
  const [previewReady, setPreviewReady] = useState(false);
  const [saveConsent, setSaveConsent] = useState(false);
  const [previewData, setPreviewData] = useState<{ dog_confidence?: number; location_label?: string | null; health_observation_summary?: string } | null>(null);
  const [emergencyPhoto, setEmergencyPhoto] = useState<File | null>(null);

  const invalidatePreview = () => {
    setPreviewReady(false);
    setPreviewData(null);
    setSaveConsent(false);
  };

  const sendSighting = async (item: {
    file: Blob;
    filename: string;
    workflow: "new" | "existing";
    code: string;
    neighbourhood: string;
    consent: boolean;
    confirm?: boolean;
  }) => {
    const body = new FormData();
    body.append("file", item.file, item.filename);
    body.append("workflow", item.workflow);
    if (item.workflow === "existing") body.append("public_code", item.code);
    if (item.neighbourhood) body.append("location_label", item.neighbourhood);
    body.append("location_consent", String(item.consent));
    body.append("confirm", String(item.confirm ?? true));
    return request<{
      state?: string;
      message?: string;
      public_code?: string;
      dog_id?: string;
      candidates?: { dog_id: string; public_code: string }[];
      dog_confidence?: number;
      location_label?: string | null;
      health_observation_summary?: string;
    }>("/registry/sightings", { method: "POST", body });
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
    if (submitting.current) return;
    if (!file) {
      setSavedCode("");
      return setMessage("Choose a photo first.");
    }
    if (!navigator.onLine && !previewReady) {
      setMessage("A connected review is required before saving this sighting. Reconnect and try again.");
      return;
    }
    if (previewReady && !saveConsent) {
      setMessage("Review the preview and confirm that you want to save this sighting.");
      return;
    }
    submitting.current = true;
    setSaving(true);
    setMessage("");
    setSuggestedDog(null);
    try {
      const prepared = await prepareForUpload(file);
      if (!previewReady) {
        const data = await sendSighting({ file: prepared.blob, filename: prepared.filename, workflow: workflow as "new" | "existing", code, neighbourhood, consent, confirm: false });
        if (data.state === "existing_match") {
          setSuggestedDog(data.candidates?.[0] ?? null);
          setMessage(data.message ?? "This photo may already belong to a registered dog.");
          return;
        }
        setPreviewData(data);
        setPreviewReady(data.state === "preview");
        setSaveConsent(false);
        setMessage(data.message ?? "Review the details below before saving.");
        return;
      }
      const item = { file: prepared.blob, filename: prepared.filename, workflow: workflow as "new" | "existing", code, neighbourhood, consent, confirm: true };
      if (!navigator.onLine) {
        await enqueueSighting(item);
        setQueuedCount((count) => count + 1);
        setMessage("You are offline. The photo is safely queued on this device and will retry when you reconnect.");
        return;
      }
      setSavedCode("");
      setSavedDogId("");
      const data = await sendSighting(item);
      if (data.state === "existing_match") {
        setSavedCode("");
        setSuggestedDog(data.candidates?.[0] ?? null);
        setMessage(data.message ?? "This photo may already belong to a registered dog.");
        return;
      }
      setSavedCode(data.public_code ?? "");
      setSavedDogId(data.dog_id ?? "");
      setMessage("Sighting saved successfully. The photo and its identity evidence are now part of the care passport.");
      setPreviewReady(false);
      setPreviewData(null);
      setSaveConsent(false);
    } catch (error: unknown) {
      setMessage(error instanceof ApiError ? error.message : !navigator.onLine && previewReady ? "You are offline and this browser could not save the photo queue. Keep the photo and try again when connected." : previewReady ? "Could not save the sighting. Please try again." : "Could not prepare the preview. Please try again.");
    } finally {
      submitting.current = false;
      setSaving(false);
    }
  };
  return <div className="capture-page">
    <section className="emergency-sighting-card" aria-labelledby="emergency-sighting-heading">
      <div>
        <p className="eyebrow">Urgent help</p>
        <h2 id="emergency-sighting-heading">Is this dog in danger?</h2>
        <p>Take a photo and go straight to the symptom check and nearby-vet guidance.</p>
      </div>
      <PhotoCapture id="emergency-photo" file={emergencyPhoto} disabled={saving} onChange={setEmergencyPhoto} title="Emergency photo" alt="Emergency dog photo" help="One clear photo helps you describe what you see." />
      <button className="btn emergency-sighting-button" type="button" disabled={!emergencyPhoto} onClick={() => { sessionStorage.setItem("furever-emergency-photo-ready", "true"); navigate("/triage?emergency=1"); }}>Start emergency check</button>
    </section>
    <section className="capture-card">
      <p className="eyebrow">Furever community registry</p><h1>Register a street dog</h1>
      <p className="capture-intro">Add one clear photo to create or update a shared care passport. The same photo can be searched again later; repeat checks are allowed.</p>
      <form onSubmit={submit} aria-label="Register a street-dog sighting">
        <div className="capture-photo-column">
        <PhotoCapture id="capture-photo" file={file} disabled={saving} onChange={(next) => { setFile(next); invalidatePreview(); setMessage(""); setSavedCode(""); setSavedDogId(""); setSuggestedDog(null); }} alt="Photo to review before saving" help="Use a well-lit photo where the dog is visible. Original metadata is not retained." />
        </div>
        <div className="capture-details-column">
        <fieldset disabled={saving}><legend>Is this a new dog or one already registered?</legend><label><input type="radio" checked={workflow === "new"} onChange={() => { setWorkflow("new"); invalidatePreview(); }} /> <span><strong>New dog</strong><small>Create a new care passport</small></span></label><label><input type="radio" checked={workflow === "existing"} onChange={() => { setWorkflow("existing"); invalidatePreview(); }} /> <span><strong>Existing dog</strong><small>Add another sighting to its passport</small></span></label></fieldset>
        {workflow === "existing" && <label className="capture-field">Registry code<input disabled={saving} value={code} onChange={e => { setCode(e.target.value); invalidatePreview(); }} placeholder="FD-AB12CD34" /></label>}
        <label className="capture-field"><span className="capture-field-title">Neighbourhood <span className="optional">optional</span></span><input disabled={saving} value={neighbourhood} onChange={e => { setNeighbourhood(e.target.value); invalidatePreview(); }} placeholder="Area or landmark" /><small>Only an approximate label is stored.</small></label>
        <label className="consent"><input type="checkbox" disabled={saving} checked={consent} onChange={e => { setConsent(e.target.checked); invalidatePreview(); }} /> <span>I consent to storing an approximate location, not my precise GPS.<small>Leave this off if you do not want to share a neighbourhood.</small></span></label>
        {previewReady && <section className="capture-preview-summary" aria-labelledby="capture-preview-heading">
          <h2 id="capture-preview-heading">Review before saving</h2>
          <p><strong>Photo:</strong> {file?.name}</p>
          <p><strong>Dog detection:</strong> {previewData?.dog_confidence ? `${Math.round(previewData.dog_confidence * 100)}% confidence` : "passed"}</p>
          <p><strong>Location:</strong> {neighbourhood || "No neighbourhood will be stored"}</p>
          <p><strong>Health:</strong> {previewData?.health_observation_summary}</p>
          <label className="consent"><input type="checkbox" disabled={saving} checked={saveConsent} onChange={e => setSaveConsent(e.target.checked)} /> <span>I reviewed this preview and consent to saving this photo and the choices above.</span></label>
        </section>}
        <LoadingStatus active={saving} title={previewReady ? "Saving your sighting" : "Checking your photo"} detail={previewReady ? "Adding this sighting to the care passport." : "Looking for a dog and preparing your review. Your photo has not been saved yet."} />
        <button type="submit" disabled={saving || (workflow === "existing" && !code.trim()) || (previewReady && !saveConsent)} aria-busy={saving}>{saving ? previewReady ? "Saving sighting…" : "Checking photo…" : previewReady ? "Confirm and save" : workflow === "new" ? "Review before saving" : "Review follow-up"}</button>
        </div>
      </form>
      {message && <p className={`capture-message ${savedCode ? "capture-success" : ""}`} role={savedCode ? "status" : "alert"}>{message}</p>}
      {queuedCount > 0 && <p className="registry-help" role="status">{queuedCount} sighting {queuedCount === 1 ? "is" : "are"} queued on this device and will retry when online.</p>}
      {suggestedDog && <div className="registry-code-panel"><span>Suggested existing passport</span><strong>{suggestedDog.public_code}</strong><div className="registry-code-actions"><Link className="registry-inline-link" to={`/report?workflow=existing&code=${suggestedDog.public_code}`}>Use this passport</Link><Link className="registry-inline-link" to={`/registry/dogs/${suggestedDog.dog_id}/chat`}>Ask the care assistant about this dog</Link></div></div>}
      {savedCode && <div className="registry-code-panel"><span>Your registry code</span><strong>{savedCode}</strong><small>Save this code so others can find the same dog.</small><div className="registry-code-actions"><Link className="registry-inline-link" to={`/registry/dogs/${savedDogId}`}>Open the care passport</Link><Link className="registry-inline-link" to={`/registry/dogs/${savedDogId}/chat`}>Ask the care assistant about this dog</Link></div></div>}
      <div className="have-pet-dog-panel"><div><strong>Have a Pet Dog?</strong><span>Create a private profile for your own dog, with photos, reminders, and care history.</span></div><Link className="btn btn-secondary" to="/login">Open Pet Dog login</Link></div>
    </section>
  </div>;
}
