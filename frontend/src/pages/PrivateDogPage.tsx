import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { PhotoCapture } from "../components/PhotoCapture";
import { ApiError, api, subscribeToProgress, type AnalysisResult } from "../lib/api";
import { ownersApi, type LostDogCase, type PrivateDogProfile, type PrivatePassport } from "../lib/ownersApi";
import { prepareForUpload } from "../lib/downscale";

const OWNER_TOKEN = "furever-owner-token";

export function PrivateDogPage() {
  const { dogId } = useParams();
  const navigate = useNavigate();
  const token = localStorage.getItem(OWNER_TOKEN);
  const [dog, setDog] = useState<PrivateDogProfile | null>(null);
  const [name, setName] = useState("");
  const [birthday, setBirthday] = useState("");
  const [breed, setBreed] = useState("");
  const [sex, setSex] = useState("");
  const [weight, setWeight] = useState("");
  const [allergies, setAllergies] = useState("");
  const [medicalConditions, setMedicalConditions] = useState("");
  const [error, setError] = useState("");
  const [photo, setPhoto] = useState<File | null>(null);
  const [photoMessage, setPhotoMessage] = useState("");
  const [photoBusy, setPhotoBusy] = useState(false);
  const [analysisBusy, setAnalysisBusy] = useState(false);
  const [analysisStage, setAnalysisStage] = useState("");
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [analysisPhotoId, setAnalysisPhotoId] = useState<string | null>(null);
  const [breedConfirmation, setBreedConfirmation] = useState("");
  const [passport, setPassport] = useState<PrivatePassport | null>(null);
  const [photoPreviews, setPhotoPreviews] = useState<Record<string, string>>({});
  const [eventType, setEventType] = useState("Care note");
  const [eventSummary, setEventSummary] = useState("");
  const [reminderTitle, setReminderTitle] = useState("");
  const [reminderDue, setReminderDue] = useState("");
  const [lostCases, setLostCases] = useState<LostDogCase[]>([]);
  const [lostMarkings, setLostMarkings] = useState("");
  const [lostArea, setLostArea] = useState("");
  const [lostExpiry, setLostExpiry] = useState("");
  const [lostOpen, setLostOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [actionBusy, setActionBusy] = useState(false);
  const [actionMessage, setActionMessage] = useState("");

  useEffect(() => {
    if (!token || !dogId) return;
    let cancelled = false;
    ownersApi.passport(token, dogId)
      .then((nextPassport) => {
        if (cancelled) return;
        const selected = nextPassport.dog;
        setDog(selected); setName(selected.name); setBirthday(selected.date_of_birth ?? "");
        setBreed(selected.breed ?? ""); setSex(selected.sex ?? ""); setWeight(selected.weight_kg?.toString() ?? "");
        setAllergies(selected.allergies ?? ""); setMedicalConditions(selected.medical_conditions ?? "");
        setPassport(nextPassport);
        return ownersApi.lostCases(token, dogId)
          .then((nextLostCases) => { if (!cancelled) setLostCases(nextLostCases); })
          .catch(() => { if (!cancelled) setLostCases([]); });
      })
      .catch((err) => { if (!cancelled) setError(err instanceof ApiError ? err.message : "The pet profile could not be loaded."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [dogId, token]);

  useEffect(() => {
    if (!token || !passport) return;
    let cancelled = false;
    const urls: string[] = [];
    void Promise.all(passport.photos.map(async (item) => {
      const response = await fetch(`/api${item.url}`, { headers: { Authorization: `Bearer ${token}` } });
      if (!response.ok) return [item.id, ""] as const;
      const url = URL.createObjectURL(await response.blob()); urls.push(url); return [item.id, url] as const;
    })).then((entries) => { if (!cancelled) setPhotoPreviews(Object.fromEntries(entries)); });
    return () => { cancelled = true; urls.forEach((url) => URL.revokeObjectURL(url)); };
  }, [passport, token]);

  if (!token) return <Navigate to="/owner-login" replace />;
  if (error) return <div className="flow-panel" role="alert"><h1>Pet profile unavailable</h1><p>{error}</p><div className="flow-actions"><button className="btn btn-primary" type="button" onClick={() => window.location.reload()}>Try again</button><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div></div>;
  if (loading) return <div className="registry-page"><LoadingStatus active title="Loading pet profile" detail="Preparing the passport, private records, and lost-dog settings." /></div>;
  if (!dog) return <div className="flow-panel"><h1>Pet profile</h1><p>This pet profile could not be found in your account.</p><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div>;

  const ownerToken = token;
  const selectedDog = dog;
  const activeLostCase = lostCases.find((item) => item.status === "active" || item.status === "paused");
  const primaryPhoto = passport?.photos.find((item) => item.is_primary) ?? passport?.photos[0] ?? null;

  async function save(event: FormEvent) {
    event.preventDefault();
    try {
      const updated = await ownersApi.updateDog(ownerToken, selectedDog.id, {
        name: name.trim(), date_of_birth: birthday || undefined, breed: breed.trim() || undefined,
        sex: sex.trim() || undefined, weight_kg: weight ? Number(weight) : undefined,
        allergies: allergies.trim() || undefined, medical_conditions: medicalConditions.trim() || undefined,
      });
      setDog(updated); setEditing(false);
    } catch (err) { setError(err instanceof ApiError ? err.message : "The pet profile could not be updated."); }
  }

  async function uploadPhoto() {
    if (!photo) return;
    setPhotoBusy(true); setAnalysisBusy(false); setAnalysis(null); setPhotoMessage(""); setError("");
    try {
      const prepared = await prepareForUpload(photo);
      const savedPhoto = await ownersApi.uploadPhoto(ownerToken, selectedDog.id, prepared.blob, prepared.filename);
      setAnalysisPhotoId(savedPhoto.id);
      setPhoto(null);
      setPhotoMessage("Pet photo saved privately. AI analysis is now checking breed and visible appearance details.");
      const analysisId = await api.upload(prepared.blob, prepared.filename);
      setPhotoBusy(false); setAnalysisBusy(true); setAnalysisStage("Preparing the photo");
      let stop = () => {};
      stop = subscribeToProgress(analysisId, (update) => setAnalysisStage(update.label), (state) => {
        void api.result(analysisId).then((result) => {
          setAnalysis(result); setAnalysisBusy(false); setAnalysisStage(state === "complete" ? "Analysis complete" : `Analysis ${state}`); stop();
          void ownersApi.savePhotoAnalysis(ownerToken, selectedDog.id, savedPhoto.id, { analysis_id: analysisId, state, packet: result.packet as Record<string, unknown> | null })
            .then(() => ownersApi.passport(ownerToken, selectedDog.id))
            .then(setPassport)
            .catch(() => setPhotoMessage("The photo was saved, but its AI provenance could not be recorded yet."));
        }).catch(() => { setAnalysisBusy(false); setAnalysisStage("Analysis could not be loaded"); stop(); });
      }, () => { setAnalysisBusy(false); setAnalysisStage("Analysis could not be completed"); void ownersApi.savePhotoAnalysis(ownerToken, selectedDog.id, savedPhoto.id, { analysis_id: analysisId, state: "failed", packet: null }); });
    } catch (err) {
      setPhotoBusy(false);
      setPhotoMessage(err instanceof ApiError ? err.message : "The private photo or its AI analysis could not be completed.");
    }
  }

  async function setPrimaryPhoto(photoId: string) {
    try { await ownersApi.setPrimaryPhoto(ownerToken, selectedDog.id, photoId); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); setPhotoMessage("Primary pet photo updated."); }
    catch (err) { setPhotoMessage(err instanceof ApiError ? err.message : "The primary photo could not be updated."); }
  }

  async function confirmBreed() {
    if (!analysisPhotoId) return;
    try { await ownersApi.confirmPhotoBreed(ownerToken, selectedDog.id, analysisPhotoId, breedConfirmation.trim() || null); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); setPhotoMessage(breedConfirmation.trim() ? "Your confirmed breed was saved separately from the AI suggestion." : "The breed remains unconfirmed."); }
    catch (err) { setPhotoMessage(err instanceof ApiError ? err.message : "The breed confirmation could not be saved."); }
  }

  async function addEvent() { if (!eventSummary.trim() || actionBusy) return; setActionBusy(true); setActionMessage(""); try { await ownersApi.addCareEvent(ownerToken, selectedDog.id, { event_type: eventType, summary: eventSummary.trim() }); setEventSummary(""); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); setActionMessage("Timeline note saved."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The timeline note could not be saved. Please try again."); } finally { setActionBusy(false); } }
  async function addReminder() { if (!reminderTitle.trim() || !reminderDue || actionBusy) return; setActionBusy(true); setActionMessage(""); try { await ownersApi.addReminder(ownerToken, selectedDog.id, { title: reminderTitle.trim(), due_at: new Date(reminderDue).toISOString() }); setReminderTitle(""); setReminderDue(""); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); setActionMessage("Reminder added."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The reminder could not be saved. Please try again."); } finally { setActionBusy(false); } }
  async function completeReminder(id: string, completed: boolean) { if (actionBusy) return; setActionBusy(true); setActionMessage(""); try { await ownersApi.completeReminder(ownerToken, selectedDog.id, id, completed); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); setActionMessage(completed ? "Reminder marked complete." : "Reminder reopened."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The reminder could not be updated. Please try again."); } finally { setActionBusy(false); } }
  async function createLostCase() { if (!lostMarkings.trim() || !lostArea.trim() || actionBusy) return; setActionBusy(true); setActionMessage(""); try { const created = await ownersApi.createLostCase(ownerToken, selectedDog.id, { public_markings: lostMarkings.trim(), general_area: lostArea.trim(), contact_method: "platform_relay", expires_at: lostExpiry ? new Date(lostExpiry).toISOString() : undefined }); setLostCases([created, ...lostCases]); setLostMarkings(""); setLostArea(""); setLostExpiry(""); setActionMessage("Limited lost-dog alert published."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The lost-dog alert could not be published. Please try again."); } finally { setActionBusy(false); } }
  async function updateLostCase(caseId: string, status: string) { if (actionBusy) return; setActionBusy(true); setActionMessage(""); try { const updated = await ownersApi.updateLostCase(ownerToken, caseId, { status }); setLostCases(lostCases.map((item) => item.id === caseId ? updated : item)); setActionMessage(status === "recovered" ? "Lost-dog alert marked recovered." : "Lost-dog alert updated."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The lost-dog alert could not be updated. Please try again."); } finally { setActionBusy(false); } }

  return <div className="registry-page private-dog-page" data-editing={editing}>
    <LoadingStatus active={actionBusy} title="Saving your pet’s record" detail="Your changes are being saved. Please keep this page open." variant="inline" />
    {actionMessage && <p className="registry-message" role="status">{actionMessage}</p>}
    <header className="private-dog-hero"><div className="private-dog-hero-copy"><p className="eyebrow">Pet dog passport</p><h1>{dog.name}</h1><p>Private to you and invited caregivers. Nothing here is published to the street-dog registry.</p><div className="private-dog-hero-meta"><span>{dog.breed || "Breed not confirmed"}</span><span>{dog.date_of_birth ? `Born ${dog.date_of_birth}` : "Birthday not added"}</span></div></div><div className="private-dog-hero-photo">{primaryPhoto && photoPreviews[primaryPhoto.id] ? <img src={photoPreviews[primaryPhoto.id]} alt={`${dog.name}, primary pet photo`} /> : <div className="private-dog-hero-placeholder" aria-label="No primary pet photo">Add a pet photo</div>}<button className="btn btn-secondary" type="button" onClick={() => document.getElementById("private-dog-photo")?.focus()}>Replace photo</button></div></header>
    <section className="registry-tool-card private-dog-section pet-details-summary"><div className="private-dog-section-heading"><div><h2>Pet details</h2><p className="muted">Your saved profile information.</p></div></div><div className="pet-details-grid"><span><strong>Birthday</strong>{birthday || "Not added"}</span><span><strong>Breed</strong>{breed || "Not confirmed"}</span><span><strong>Sex</strong>{sex || "Not added"}</span><span><strong>Weight</strong>{weight ? `${weight} kg` : "Not added"}</span><span className="private-dog-wide-field"><strong>Allergies</strong>{allergies || "None recorded"}</span><span className="private-dog-wide-field"><strong>Medical details</strong>{medicalConditions || "None recorded"}</span></div><button className="btn btn-secondary pet-details-edit-button" type="button" onClick={() => setEditing(true)}>Edit details</button></section>
    <section className="registry-tool-card private-dog-section pet-details-editor"><h2>Edit pet details</h2><form className="private-dog-details-form" onSubmit={(event) => void save(event)}><label className="field"><span className="field-label">Name</span><input className="field-input" value={name} onChange={(event) => setName(event.target.value)} required /></label><label className="field"><span className="field-label">Birthday</span><input className="field-input" type="date" value={birthday} onChange={(event) => setBirthday(event.target.value)} /></label><label className="field"><span className="field-label">Breed <span className="muted">(optional)</span></span><input className="field-input" value={breed} onChange={(event) => setBreed(event.target.value)} placeholder="Known breed or mix" /></label><label className="field"><span className="field-label">Sex <span className="muted">(optional)</span></span><input className="field-input" value={sex} onChange={(event) => setSex(event.target.value)} placeholder="e.g. female" /></label><label className="field"><span className="field-label">Weight in kg <span className="muted">(optional)</span></span><input className="field-input" type="number" min="0" step="0.1" value={weight} onChange={(event) => setWeight(event.target.value)} /></label><label className="field private-dog-wide-field"><span className="field-label">Allergies</span><textarea className="field-input" value={allergies} onChange={(event) => setAllergies(event.target.value)} placeholder="Known allergies or sensitivities" /></label><label className="field private-dog-wide-field"><span className="field-label">Medical details</span><textarea className="field-input" value={medicalConditions} onChange={(event) => setMedicalConditions(event.target.value)} placeholder="Diagnoses, ongoing conditions, or important history" /></label><div className="flow-actions private-dog-wide-field"><button className="btn btn-primary" type="submit">Save pet details</button><button className="btn btn-secondary" type="button" onClick={() => { setName(selectedDog.name); setBirthday(selectedDog.date_of_birth ?? ""); setBreed(selectedDog.breed ?? ""); setSex(selectedDog.sex ?? ""); setWeight(selectedDog.weight_kg?.toString() ?? ""); setAllergies(selectedDog.allergies ?? ""); setMedicalConditions(selectedDog.medical_conditions ?? ""); setEditing(false); }}>Cancel</button></div></form></section>
    <section className="registry-tool-card private-dog-section"><h2>Photos and AI observations</h2><p className="muted">Every saved pet photo is analyzed for breed clues and visible appearance observations. These are advisory, not a diagnosis.</p><PhotoCapture id="private-dog-photo" file={photo} onChange={(next) => { setPhoto(next); setPhotoMessage(""); }} alt="Pet photo preview" title="Pet photo" help="Take a new photo or choose a file. The saved copy is rewritten without original metadata." /><LoadingStatus active={photoBusy || analysisBusy} title={photoBusy ? "Saving pet photo" : "Analyzing pet photo"} detail={analysisStage || "Checking breed clues, coat, posture, and image quality."} /><button className="btn btn-primary" type="button" disabled={!photo || photoBusy || analysisBusy} onClick={() => void uploadPhoto()}>{photoBusy ? "Saving photo…" : analysisBusy ? "Analyzing photo…" : "Save and analyze photo"}</button>{photoMessage && <p className="registry-message" role="status">{photoMessage}</p>}{analysis?.packet && <div className="private-analysis-result" aria-live="polite"><strong>Latest AI observations</strong><span>Breed clue: {analysis.packet.breed_prediction?.top_1?.breed ?? "Not enough evidence"}</span><span>Coat: {analysis.packet.appearance?.coat_pattern ?? "Not recorded"} · {analysis.packet.appearance?.coat_length ?? "length unknown"}</span><span>Decision: {analysis.packet.breed_prediction?.decision ?? "insufficient evidence"}</span><small>AI-generated observations are unconfirmed and should be reviewed with a veterinarian where relevant.</small><div className="breed-confirmation"><label className="field"><span className="field-label">Your breed confirmation (optional)</span><input className="field-input" value={breedConfirmation} onChange={(event) => setBreedConfirmation(event.target.value)} placeholder="Confirm, correct, or leave uncertain" /></label><button className="btn btn-secondary" type="button" onClick={() => void confirmBreed()}>Save breed decision</button></div></div>}<div className="private-photo-gallery" aria-label="Pet photo gallery">{passport?.photos.map((item) => <article className="private-photo-card" key={item.id}>{photoPreviews[item.id] ? <img src={photoPreviews[item.id]} alt={`${dog.name} pet photo`} /> : <div className="private-photo-placeholder">Loading private photo…</div>}<div><strong>{item.is_primary ? "Primary photo" : "Pet photo"}</strong><span>AI status: {item.analysis.state}</span>{item.analysis.ai_breed && <span>AI clue: {item.analysis.ai_breed}</span>}{item.analysis.owner_confirmed_breed && <span>Owner confirmed: {item.analysis.owner_confirmed_breed}</span>}{!item.is_primary && <button className="btn btn-secondary" type="button" onClick={() => void setPrimaryPhoto(item.id)}>Use as primary</button>}</div></article>)}</div></section>
    <section className="registry-tool-card private-dog-section"><h2>Care timeline</h2><form className="auth-form" onSubmit={(event) => { event.preventDefault(); void addEvent(); }}><input className="field-input" value={eventType} onChange={(event) => setEventType(event.target.value)} placeholder="Event type" /><textarea className="field-input" value={eventSummary} onChange={(event) => setEventSummary(event.target.value)} placeholder="What happened?" required /><button className="btn btn-primary" type="submit">Add private care event</button></form>{passport?.timeline.map((item) => <article className="registry-list-item" key={`${item.kind}-${item.id}`}><strong>{item.title}</strong><p>{item.summary}</p><small>{new Date(item.occurred_at).toLocaleString()} · {item.source} · {item.verification_status} · {item.visibility}</small></article>)}</section>
    <section className="registry-tool-card private-dog-section"><h2>Reminders</h2><p className="muted">Use reminders for vaccines, medication, grooming, or appointments.</p><form className="private-dog-reminder-form" onSubmit={(event) => { event.preventDefault(); void addReminder(); }}><input className="field-input" value={reminderTitle} onChange={(event) => setReminderTitle(event.target.value)} placeholder="Reminder title" required /><input className="field-input" type="datetime-local" value={reminderDue} onChange={(event) => setReminderDue(event.target.value)} required /><button className="btn btn-primary" type="submit">Add reminder</button></form>{passport?.reminders.length ? <div className="reminder-list">{passport.reminders.map((reminder) => <label className={`reminder-row${reminder.completed_at ? " is-complete" : ""}`} key={reminder.id}><input type="checkbox" checked={Boolean(reminder.completed_at)} onChange={(event) => void completeReminder(reminder.id, event.target.checked)} /><span className="reminder-row-copy"><strong>{reminder.title}</strong><small>{reminder.completed_at ? `Completed ${new Date(reminder.completed_at).toLocaleString()}` : `Due ${new Date(reminder.due_at).toLocaleString()}`}</small></span><span className="reminder-row-state">{reminder.completed_at ? "Done" : "Open"}</span></label>)}</div> : <p className="registry-empty">No reminders yet. Add one for the next care task.</p>}</section>
    <section className="registry-tool-card private-dog-section assistant-entry-card"><div><p className="eyebrow">Private care support</p><h2>Ask the AI care assistant</h2><p className="muted">Ask questions about {dog.name}. The assistant can use this pet’s saved medical details and recent private records, while staying observation-only and non-diagnostic.</p></div><Link className="btn btn-primary" to={`/triage?privateDogId=${selectedDog.id}`}>Ask about {dog.name}</Link></section>
    <section className="registry-tool-card private-dog-section lost-dog-section"><div className="private-dog-section-heading"><div><h2>Lost dog</h2><p className="muted">Publish only a limited alert if {dog.name} is missing.</p></div><button className="btn btn-secondary lost-dog-trigger" type="button" onClick={() => setLostOpen((open) => !open)}>{lostOpen ? "Close details" : activeLostCase ? "Manage alert" : "Dog missing"}</button></div>{activeLostCase && !lostOpen && <p className="registry-message">Current alert: {activeLostCase.status} · {activeLostCase.general_area}</p>}{lostOpen && <div className="lost-dog-details">{lostCases.map((item) => <article className="registry-list-item" key={item.id}><strong>{item.status}</strong><p>{item.general_area} · contact through {item.contact_method}</p>{item.status === "active" && <><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "paused")}>Pause</button><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "recovered")}>Mark recovered</button></>}</article>)}{!lostCases.some((item) => item.status === "active" || item.status === "paused") && <form className="auth-form" onSubmit={(event) => { event.preventDefault(); void createLostCase(); }}><textarea className="field-input" value={lostMarkings} onChange={(event) => setLostMarkings(event.target.value)} placeholder="Public identifying markings" required /><input className="field-input" value={lostArea} onChange={(event) => setLostArea(event.target.value)} placeholder="General area, not an exact address" required /><input className="field-input" type="datetime-local" value={lostExpiry} onChange={(event) => setLostExpiry(event.target.value)} /><button className="btn btn-primary" type="submit">Publish limited lost alert</button></form>}</div>}</section>
    <button className="btn btn-secondary" type="button" onClick={() => navigate("/my-dogs")}>Back to My Dogs</button>
  </div>;
}
