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
  const [passport, setPassport] = useState<PrivatePassport | null>(null);
  const [eventType, setEventType] = useState("Care note");
  const [eventSummary, setEventSummary] = useState("");
  const [reminderTitle, setReminderTitle] = useState("");
  const [reminderDue, setReminderDue] = useState("");
  const [lostCases, setLostCases] = useState<LostDogCase[]>([]);
  const [lostMarkings, setLostMarkings] = useState("");
  const [lostArea, setLostArea] = useState("");
  const [lostExpiry, setLostExpiry] = useState("");
  const [lostOpen, setLostOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token || !dogId) return;
    let cancelled = false;
    Promise.all([ownersApi.listDogs(token), ownersApi.passport(token, dogId), ownersApi.lostCases(token, dogId)])
      .then(([dogs, nextPassport, nextLostCases]) => {
        const selected = dogs.find((item) => item.id === dogId) ?? null;
        if (!cancelled && selected) {
          setDog(selected); setName(selected.name); setBirthday(selected.date_of_birth ?? "");
          setBreed(selected.breed ?? ""); setSex(selected.sex ?? ""); setWeight(selected.weight_kg?.toString() ?? "");
          setAllergies(selected.allergies ?? ""); setMedicalConditions(selected.medical_conditions ?? "");
          setPassport(nextPassport); setLostCases(nextLostCases);
        }
      })
      .catch((err) => { if (!cancelled) setError(err instanceof ApiError ? err.message : "The private dog could not be loaded."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [dogId, token]);

  if (!token) return <Navigate to="/owner-login" replace />;
  if (error) return <div className="flow-panel" role="alert"><h1>Private profile unavailable</h1><p>{error}</p><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div>;
  if (loading) return <div className="registry-page"><LoadingStatus active title="Loading private dog profile" detail="Preparing the passport, private records, and lost-dog settings." /></div>;
  if (!dog) return <div className="flow-panel"><h1>Private profile</h1><p>This dog profile could not be found in your account.</p><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div>;

  const ownerToken = token;
  const selectedDog = dog;
  const activeLostCase = lostCases.find((item) => item.status === "active" || item.status === "paused");

  async function save(event: FormEvent) {
    event.preventDefault();
    try {
      const updated = await ownersApi.updateDog(ownerToken, selectedDog.id, {
        name: name.trim(), date_of_birth: birthday || undefined, breed: breed.trim() || undefined,
        sex: sex.trim() || undefined, weight_kg: weight ? Number(weight) : undefined,
        allergies: allergies.trim() || undefined, medical_conditions: medicalConditions.trim() || undefined,
      });
      setDog(updated);
    } catch (err) { setError(err instanceof ApiError ? err.message : "The private profile could not be updated."); }
  }

  async function uploadPhoto() {
    if (!photo) return;
    setPhotoBusy(true); setAnalysisBusy(false); setAnalysis(null); setPhotoMessage(""); setError("");
    try {
      const prepared = await prepareForUpload(photo);
      await ownersApi.uploadPhoto(ownerToken, selectedDog.id, prepared.blob, prepared.filename);
      setPhoto(null);
      setPhotoMessage("Private photo saved. AI analysis is now checking breed and visible appearance details.");
      const analysisId = await api.upload(prepared.blob, prepared.filename);
      setPhotoBusy(false); setAnalysisBusy(true); setAnalysisStage("Preparing the photo");
      let stop = () => {};
      stop = subscribeToProgress(analysisId, (update) => setAnalysisStage(update.label), (state) => {
        void api.result(analysisId).then((result) => {
          setAnalysis(result); setAnalysisBusy(false); setAnalysisStage(state === "complete" ? "Analysis complete" : `Analysis ${state}`); stop();
        }).catch(() => { setAnalysisBusy(false); setAnalysisStage("Analysis could not be loaded"); stop(); });
      }, () => { setAnalysisBusy(false); setAnalysisStage("Analysis could not be completed"); });
    } catch (err) {
      setPhotoBusy(false);
      setPhotoMessage(err instanceof ApiError ? err.message : "The private photo or its AI analysis could not be completed.");
    }
  }

  async function addEvent() { if (!eventSummary.trim()) return; await ownersApi.addCareEvent(ownerToken, selectedDog.id, { event_type: eventType, summary: eventSummary.trim() }); setEventSummary(""); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); }
  async function addReminder() { if (!reminderTitle.trim() || !reminderDue) return; await ownersApi.addReminder(ownerToken, selectedDog.id, { title: reminderTitle.trim(), due_at: new Date(reminderDue).toISOString() }); setReminderTitle(""); setReminderDue(""); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); }
  async function completeReminder(id: string, completed: boolean) { await ownersApi.completeReminder(ownerToken, selectedDog.id, id, completed); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); }
  async function createLostCase() { if (!lostMarkings.trim() || !lostArea.trim()) return; const created = await ownersApi.createLostCase(ownerToken, selectedDog.id, { public_markings: lostMarkings.trim(), general_area: lostArea.trim(), contact_method: "platform_relay", expires_at: lostExpiry ? new Date(lostExpiry).toISOString() : undefined }); setLostCases([created, ...lostCases]); setLostMarkings(""); setLostArea(""); setLostExpiry(""); }
  async function updateLostCase(caseId: string, status: string) { const updated = await ownersApi.updateLostCase(ownerToken, caseId, { status }); setLostCases(lostCases.map((item) => item.id === caseId ? updated : item)); }

  return <div className="registry-page private-dog-page">
    <header className="registry-heading"><div className="registry-heading-copy"><p className="eyebrow">Private dog passport</p><h1>{dog.name}</h1><p>Private to you and invited caregivers. Nothing here is published to the street-dog registry.</p></div><Link className="btn btn-secondary" to={`/triage?privateDogId=${selectedDog.id}`}>Ask the care assistant</Link></header>
    <section className="registry-tool-card private-dog-section"><h2>Dog details</h2><form className="private-dog-details-form" onSubmit={(event) => void save(event)}><label className="field"><span className="field-label">Name</span><input className="field-input" value={name} onChange={(event) => setName(event.target.value)} required /></label><label className="field"><span className="field-label">Birthday</span><input className="field-input" type="date" value={birthday} onChange={(event) => setBirthday(event.target.value)} /></label><label className="field"><span className="field-label">Breed <span className="muted">(optional)</span></span><input className="field-input" value={breed} onChange={(event) => setBreed(event.target.value)} placeholder="Known breed or mix" /></label><label className="field"><span className="field-label">Sex <span className="muted">(optional)</span></span><input className="field-input" value={sex} onChange={(event) => setSex(event.target.value)} placeholder="e.g. female" /></label><label className="field"><span className="field-label">Weight in kg <span className="muted">(optional)</span></span><input className="field-input" type="number" min="0" step="0.1" value={weight} onChange={(event) => setWeight(event.target.value)} /></label><label className="field private-dog-wide-field"><span className="field-label">Allergies</span><textarea className="field-input" value={allergies} onChange={(event) => setAllergies(event.target.value)} placeholder="Known allergies or sensitivities" /></label><label className="field private-dog-wide-field"><span className="field-label">Medical details</span><textarea className="field-input" value={medicalConditions} onChange={(event) => setMedicalConditions(event.target.value)} placeholder="Diagnoses, ongoing conditions, or important history" /></label><button className="btn btn-primary private-dog-wide-field" type="submit">Save dog details</button></form></section>
    <section className="registry-tool-card private-dog-section"><h2>Photos and AI observations</h2><p className="muted">Every saved private photo is analyzed for breed clues and visible appearance observations. These are advisory, not a diagnosis.</p><PhotoCapture id="private-dog-photo" file={photo} onChange={(next) => { setPhoto(next); setPhotoMessage(""); }} alt="Private dog photo preview" help="Take a new photo or choose a file. The saved copy is rewritten without original metadata." /><LoadingStatus active={photoBusy || analysisBusy} title={photoBusy ? "Saving private photo" : "Analyzing private dog photo"} detail={analysisStage || "Checking breed clues, coat, posture, and image quality."} /><button className="btn btn-primary" type="button" disabled={!photo || photoBusy || analysisBusy} onClick={() => void uploadPhoto()}>{photoBusy ? "Saving photo…" : analysisBusy ? "Analyzing photo…" : "Save and analyze photo"}</button>{photoMessage && <p className="registry-message" role="status">{photoMessage}</p>}{analysis?.packet && <div className="private-analysis-result" aria-live="polite"><strong>Latest AI observations</strong><span>Breed clue: {analysis.packet.breed_prediction?.top_1?.breed ?? "Not enough evidence"}</span><span>Coat: {analysis.packet.appearance?.coat_pattern ?? "Not recorded"} · {analysis.packet.appearance?.coat_length ?? "length unknown"}</span><span>Decision: {analysis.packet.breed_prediction?.decision ?? "insufficient evidence"}</span><small>AI-generated observations are unconfirmed and should be reviewed with a veterinarian where relevant.</small></div>}</section>
    <section className="registry-tool-card private-dog-section"><h2>Care timeline</h2><form className="auth-form" onSubmit={(event) => { event.preventDefault(); void addEvent(); }}><input className="field-input" value={eventType} onChange={(event) => setEventType(event.target.value)} placeholder="Event type" /><textarea className="field-input" value={eventSummary} onChange={(event) => setEventSummary(event.target.value)} placeholder="What happened?" required /><button className="btn btn-primary" type="submit">Add private care event</button></form>{passport?.timeline.map((item) => <article className="registry-list-item" key={`${item.kind}-${item.id}`}><strong>{item.title}</strong><p>{item.summary}</p><small>{new Date(item.occurred_at).toLocaleString()} · {item.source} · {item.verification_status} · {item.visibility}</small></article>)}</section>
    <section className="registry-tool-card private-dog-section"><h2>Reminders</h2><p className="muted">Use reminders for vaccines, medication, grooming, or appointments.</p><form className="private-dog-reminder-form" onSubmit={(event) => { event.preventDefault(); void addReminder(); }}><input className="field-input" value={reminderTitle} onChange={(event) => setReminderTitle(event.target.value)} placeholder="Reminder title" required /><input className="field-input" type="datetime-local" value={reminderDue} onChange={(event) => setReminderDue(event.target.value)} required /><button className="btn btn-primary" type="submit">Add reminder</button></form>{passport?.reminders.map((reminder) => <label className="registry-list-item" key={reminder.id}><input type="checkbox" checked={Boolean(reminder.completed_at)} onChange={(event) => void completeReminder(reminder.id, event.target.checked)} /><span>{reminder.title} · due {new Date(reminder.due_at).toLocaleString()}</span></label>)}</section>
    <section className="registry-tool-card private-dog-section lost-dog-section"><div className="private-dog-section-heading"><div><h2>Lost dog</h2><p className="muted">Publish only a limited alert if {dog.name} is missing.</p></div><button className="btn btn-secondary lost-dog-trigger" type="button" onClick={() => setLostOpen((open) => !open)}>{lostOpen ? "Close details" : activeLostCase ? "Manage alert" : "Dog missing"}</button></div>{activeLostCase && !lostOpen && <p className="registry-message">Current alert: {activeLostCase.status} · {activeLostCase.general_area}</p>}{lostOpen && <div className="lost-dog-details">{lostCases.map((item) => <article className="registry-list-item" key={item.id}><strong>{item.status}</strong><p>{item.general_area} · contact through {item.contact_method}</p>{item.status === "active" && <><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "paused")}>Pause</button><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "recovered")}>Mark recovered</button></>}</article>)}{!lostCases.some((item) => item.status === "active" || item.status === "paused") && <form className="auth-form" onSubmit={(event) => { event.preventDefault(); void createLostCase(); }}><textarea className="field-input" value={lostMarkings} onChange={(event) => setLostMarkings(event.target.value)} placeholder="Public identifying markings" required /><input className="field-input" value={lostArea} onChange={(event) => setLostArea(event.target.value)} placeholder="General area, not an exact address" required /><input className="field-input" type="datetime-local" value={lostExpiry} onChange={(event) => setLostExpiry(event.target.value)} /><button className="btn btn-primary" type="submit">Publish limited lost alert</button></form>}</div>}</section>
    <button className="btn btn-secondary" type="button" onClick={() => navigate("/my-dogs")}>Back to My Dogs</button>
  </div>;
}
