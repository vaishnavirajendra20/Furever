import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";

import { PhotoCapture } from "../components/PhotoCapture";
import { ApiError } from "../lib/api";
import { ownersApi, type LostDogCase, type PrivateDogProfile, type PrivatePassport } from "../lib/ownersApi";

const OWNER_TOKEN = "furever-owner-token";

export function PrivateDogPage() {
  const { dogId } = useParams();
  const navigate = useNavigate();
  const token = localStorage.getItem(OWNER_TOKEN);
  const [dog, setDog] = useState<PrivateDogProfile | null>(null);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [photo, setPhoto] = useState<File | null>(null);
  const [photoMessage, setPhotoMessage] = useState("");
  const [passport, setPassport] = useState<PrivatePassport | null>(null);
  const [eventType, setEventType] = useState("Care note");
  const [eventSummary, setEventSummary] = useState("");
  const [reminderTitle, setReminderTitle] = useState("");
  const [reminderDue, setReminderDue] = useState("");
  const [lostCases, setLostCases] = useState<LostDogCase[]>([]);
  const [lostMarkings, setLostMarkings] = useState("");
  const [lostArea, setLostArea] = useState("");
  const [lostExpiry, setLostExpiry] = useState("");

  useEffect(() => {
    if (!token || !dogId) return;
    let cancelled = false;
    Promise.all([ownersApi.listDogs(token), ownersApi.passport(token, dogId), ownersApi.lostCases(token, dogId)])
      .then(([dogs, nextPassport, nextLostCases]) => {
        const selected = dogs.find((item) => item.id === dogId) ?? null;
        if (!cancelled) { setDog(selected); setName(selected?.name ?? ""); setPassport(nextPassport); setLostCases(nextLostCases); }
      })
      .catch((err) => { if (!cancelled) setError(err instanceof ApiError ? err.message : "The private dog could not be loaded."); });
    return () => { cancelled = true; };
  }, [dogId, token]);

  if (!token) return <Navigate to="/owner-login" replace />;
  if (error) return <div className="flow-panel" role="alert"><h1>Private profile unavailable</h1><p>{error}</p><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div>;
  if (!dog) return <div className="flow-panel"><h1>Private profile</h1><p>This dog profile could not be found in your account.</p><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div>;
  const ownerToken = token;
  const selectedDog = dog;

  async function save(event: FormEvent) {
    event.preventDefault();
    try { setDog(await ownersApi.updateDog(ownerToken, selectedDog.id, { name: name.trim() })); }
    catch (err) { setError(err instanceof ApiError ? err.message : "The private profile could not be updated."); }
  }

  async function uploadPhoto() {
    if (!photo) return;
    try {
      await ownersApi.uploadPhoto(ownerToken, selectedDog.id, photo, photo.name);
      setPhoto(null);
      setPhotoMessage("Private photo saved after metadata cleaning.");
    } catch (err) {
      setPhotoMessage(err instanceof ApiError ? err.message : "The private photo could not be saved.");
    }
  }

  async function addEvent() { if (!eventSummary.trim()) return; await ownersApi.addCareEvent(ownerToken, selectedDog.id, { event_type: eventType, summary: eventSummary.trim() }); setEventSummary(""); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); }
  async function addReminder() { if (!reminderTitle.trim() || !reminderDue) return; await ownersApi.addReminder(ownerToken, selectedDog.id, { title: reminderTitle.trim(), due_at: new Date(reminderDue).toISOString() }); setReminderTitle(""); setReminderDue(""); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); }
  async function completeReminder(id: string, completed: boolean) { await ownersApi.completeReminder(ownerToken, selectedDog.id, id, completed); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); }
  async function createLostCase() { if (!lostMarkings.trim() || !lostArea.trim()) return; const created = await ownersApi.createLostCase(ownerToken, selectedDog.id, { public_markings: lostMarkings.trim(), general_area: lostArea.trim(), contact_method: "platform_relay", expires_at: lostExpiry ? new Date(lostExpiry).toISOString() : undefined }); setLostCases([created, ...lostCases]); setLostMarkings(""); setLostArea(""); setLostExpiry(""); }
  async function updateLostCase(caseId: string, status: string) { const updated = await ownersApi.updateLostCase(ownerToken, caseId, { status }); setLostCases(lostCases.map((item) => item.id === caseId ? updated : item)); }

  return <div className="registry-page"><p className="eyebrow">Private dog passport</p><h1>{dog.name}</h1><p className="muted">{passport?.visibility.description} Nothing here is published to the street-dog registry.</p><section className="registry-tool-card"><form className="auth-form" onSubmit={(event) => void save(event)}><label className="field"><span className="field-label">Name</span><input className="field-input" value={name} onChange={(event) => setName(event.target.value)} required /></label><button className="btn btn-primary" type="submit">Save profile</button></form></section><section className="registry-tool-card"><h2>Private photos</h2><PhotoCapture id="private-dog-photo" file={photo} onChange={(next) => { setPhoto(next); setPhotoMessage(""); }} alt="Private dog photo preview" help="Take a new photo or choose a file. The saved copy is rewritten without original metadata." /><button className="btn btn-primary" type="button" disabled={!photo} onClick={() => void uploadPhoto()}>Save private photo</button>{photoMessage && <p className="registry-message" role="status">{photoMessage}</p>}</section><section className="registry-tool-card"><h2>Care timeline</h2><form className="auth-form" onSubmit={(event) => { event.preventDefault(); void addEvent(); }}><input className="field-input" value={eventType} onChange={(event) => setEventType(event.target.value)} placeholder="Event type" /><textarea className="field-input" value={eventSummary} onChange={(event) => setEventSummary(event.target.value)} placeholder="What happened?" required /><button className="btn btn-primary" type="submit">Add private care event</button></form>{passport?.timeline.map((item) => <article className="registry-list-item" key={`${item.kind}-${item.id}`}><strong>{item.title}</strong><p>{item.summary}</p><small>{new Date(item.occurred_at).toLocaleString()} · {item.source} · {item.verification_status} · {item.visibility}</small></article>)}</section><section className="registry-tool-card"><h2>Reminders</h2><form className="auth-form" onSubmit={(event) => { event.preventDefault(); void addReminder(); }}><input className="field-input" value={reminderTitle} onChange={(event) => setReminderTitle(event.target.value)} placeholder="Reminder" required /><input className="field-input" type="datetime-local" value={reminderDue} onChange={(event) => setReminderDue(event.target.value)} required /><button className="btn btn-primary" type="submit">Add reminder</button></form>{passport?.reminders.map((reminder) => <label className="registry-list-item" key={reminder.id}><input type="checkbox" checked={Boolean(reminder.completed_at)} onChange={(event) => void completeReminder(reminder.id, event.target.checked)} /><span>{reminder.title} · due {new Date(reminder.due_at).toLocaleString()}</span></label>)}</section><section className="registry-tool-card"><h2>Lost-dog alert</h2><p className="muted">Only the fields below can become public. Medical records, account details, and exact location stay private.</p>{lostCases.map((item) => <article className="registry-list-item" key={item.id}><strong>{item.status}</strong><p>{item.general_area} · contact through {item.contact_method}</p>{item.status === "active" && <><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "paused")}>Pause</button><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "recovered")}>Mark recovered</button></>}</article>)}{!lostCases.some((item) => item.status === "active" || item.status === "paused") && <form className="auth-form" onSubmit={(event) => { event.preventDefault(); void createLostCase(); }}><textarea className="field-input" value={lostMarkings} onChange={(event) => setLostMarkings(event.target.value)} placeholder="Public identifying markings" required /><input className="field-input" value={lostArea} onChange={(event) => setLostArea(event.target.value)} placeholder="General area, not an exact address" required /><input className="field-input" type="datetime-local" value={lostExpiry} onChange={(event) => setLostExpiry(event.target.value)} /><button className="btn btn-primary" type="submit">Publish limited lost alert</button></form>}</section><button className="btn btn-secondary" type="button" onClick={() => navigate("/my-dogs")}>Back to My Dogs</button></div>;
}
