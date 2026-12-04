import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { PhotoCapture } from "../components/PhotoCapture";
import { ApiError, api, subscribeToProgress, type AnalysisResult } from "../lib/api";
import { ownersApi, type LostDogCase, type PrivateDogProfile, type PrivatePassport, type PrivateTimelineEntry, type PrivateMoodEntry, type PrivateVeterinarianGrant, type PrivateVeterinaryRecord, type PrivatePhotoIdentityCheck } from "../lib/ownersApi";
import { prepareForUpload } from "../lib/downscale";
import { MOOD_OPTIONS, moodLabel } from "../lib/moodsApi";

const OWNER_TOKEN = "furever-owner-token";

function MoodHistoryChart({ entries }: { entries: PrivateMoodEntry[] }) {
  if (!entries.length) return <p className="registry-empty">Add a mood observation to start the chart. No mood is inferred from photos.</p>;
  const options = MOOD_OPTIONS;
  const values = [...entries].sort((a, b) => Date.parse(a.entry_at) - Date.parse(b.entry_at));
  const times = values.map((item) => Date.parse(item.entry_at));
  const min = Math.min(...times); const max = Math.max(...times);
  const left = 146; const right = 704; const row = 36; const top = 20;
  const height = top + options.length * row + 36;
  const x = (time: number) => min === max ? (left + right) / 2 : left + ((time - min) / (max - min)) * (right - left);
  const counts = options.map((option) => ({ label: option.label, count: values.filter((item) => item.mood === option.key).length })).filter((item) => item.count > 0);
  const dateLabel = (value: number) => new Date(value).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  return <div className="mood-chart-wrap">
    <p className="mood-chart-summary">{values.length} owner-recorded mood {values.length === 1 ? "observation" : "observations"}. {counts.map((item) => `${item.label}: ${item.count}`).join(" · ")}. Labels are categories, not a health score.</p>
    <svg className="mood-history-chart" viewBox={`0 0 720 ${height}`} role="img" aria-label={`Mood observations over time for ${values.length} entries. Categories are shown as separate rows, with no numerical score.`}>
      <title>Mood observations over time</title>
      <desc>Each dot is an owner-recorded mood observation. Mood categories are separate labels, not a numerical scale.</desc>
      {options.map((option, index) => { const cy = top + index * row + 15; return <g key={option.key}><line x1={left} x2={right} y1={cy} y2={cy} className="mood-chart-grid" /><text x={left - 10} y={cy + 4} textAnchor="end" className="mood-chart-label">{option.label}</text></g>; })}
      {values.map((item) => { const index = options.findIndex((option) => option.key === item.mood); if (index < 0) return null; const cx = x(Date.parse(item.entry_at)); const cy = top + index * row + 15; return <circle key={item.id} cx={cx} cy={cy} r="5.5" className="mood-chart-point"><title>{moodLabel(item.mood as typeof MOOD_OPTIONS[number]["key"])} — {item.time_precision === "date" ? item.entry_at : new Date(item.entry_at).toLocaleString()}</title></circle>; })}
      <text x={left} y={height - 8} className="mood-chart-date">{dateLabel(min)}</text><text x={right} y={height - 8} textAnchor="end" className="mood-chart-date">{dateLabel(max)}</text>
    </svg>
  </div>;
}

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
  const [identityCheck, setIdentityCheck] = useState<PrivatePhotoIdentityCheck | null>(null);
  const [pendingPreparedPhoto, setPendingPreparedPhoto] = useState<{ blob: Blob; filename: string } | null>(null);
  const [photoBusy, setPhotoBusy] = useState(false);
  const [analysisBusy, setAnalysisBusy] = useState(false);
  const [analysisStage, setAnalysisStage] = useState("");
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [analysisPhotoId, setAnalysisPhotoId] = useState<string | null>(null);
  const [breedConfirmation, setBreedConfirmation] = useState("");
  const [passport, setPassport] = useState<PrivatePassport | null>(null);
  const [timeline, setTimeline] = useState<PrivateTimelineEntry[]>([]);
  const [timelineHasMore, setTimelineHasMore] = useState(false);
  const [timelineFilter, setTimelineFilter] = useState("all");
  const [moods, setMoods] = useState<PrivateMoodEntry[]>([]);
  const [moodOffset, setMoodOffset] = useState(0);
  const [moodHasMore, setMoodHasMore] = useState(false);
  const [moodAt, setMoodAt] = useState(() => { const now = new Date(); now.setMinutes(now.getMinutes() - now.getTimezoneOffset()); return now.toISOString().slice(0, 16); });
  const [moodValue, setMoodValue] = useState("normal");
  const [moodNote, setMoodNote] = useState("");
  const [moodBusy, setMoodBusy] = useState(false);
  const [moodMessage, setMoodMessage] = useState("");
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
  const [vetGrants, setVetGrants] = useState<PrivateVeterinarianGrant[]>([]);
  const [vetRecords, setVetRecords] = useState<PrivateVeterinaryRecord[]>([]);
  const [vetLoginId, setVetLoginId] = useState("");
  const [vetVisitAt, setVetVisitAt] = useState(() => { const now = new Date(); now.setMinutes(now.getMinutes() - now.getTimezoneOffset()); return now.toISOString().slice(0, 16); });
  const [vetSummary, setVetSummary] = useState("");
  const [vetTreatment, setVetTreatment] = useState("");
  const [vetFollowUp, setVetFollowUp] = useState("");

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
        setTimeline(nextPassport.timeline); setTimelineHasMore(nextPassport.timeline_has_more);
        void ownersApi.veterinaryRecords(token, dogId).then((items) => { if (!cancelled) setVetRecords(items); }).catch((err) => { if (!cancelled) setActionMessage(err instanceof ApiError ? err.message : "Veterinary history could not be loaded."); });
        if (nextPassport.permissions.is_owner) void ownersApi.veterinarianGrants(token, dogId).then((items) => { if (!cancelled) setVetGrants(items); }).catch((err) => { if (!cancelled) setActionMessage(err instanceof ApiError ? err.message : "Veterinarian access could not be loaded."); });
        void ownersApi.moods(token, dogId).then((page) => { if (!cancelled) { setMoods(page.entries); setMoodOffset(page.next_offset); setMoodHasMore(page.has_more); } });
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

  if (!token) return <Navigate to="/login" replace />;
  if (error) return <div className="flow-panel" role="alert"><h1>Pet profile unavailable</h1><p>{error}</p><div className="flow-actions"><button className="btn btn-primary" type="button" onClick={() => window.location.reload()}>Try again</button><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div></div>;
  if (loading) return <div className="registry-page"><LoadingStatus active title="Loading pet profile" detail="Preparing the passport, private records, and lost-dog settings." /></div>;
  if (!dog) return <div className="flow-panel"><h1>Pet profile</h1><p>This pet profile could not be found in your account.</p><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div>;

  const ownerToken = token;
  const selectedDog = dog;
  const activeLostCase = lostCases.find((item) => item.status === "active" || item.status === "paused");
  const primaryPhoto = passport?.photos.find((item) => item.is_primary) ?? passport?.photos[0] ?? null;
  const filteredTimeline = timeline.filter((item) => {
    if (timelineFilter === "all") return true;
    if (timelineFilter === "photos") return item.kind === "photo";
    if (timelineFilter === "care") return item.kind === "care_event" || item.kind === "medication";
    if (timelineFilter === "ai") return item.kind.startsWith("ai_") || item.kind === "assistant_check";
    if (timelineFilter === "mood") return item.kind === "mood";
    return item.kind === "veterinary_visit" || item.kind === "veterinary_report" || item.kind === "owner_vet_summary";
  });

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

  async function uploadPhoto(identityConfirmed = false) {
    if (!photo && !pendingPreparedPhoto) return;
    setPhotoBusy(true); setAnalysisBusy(false); setAnalysis(null); setPhotoMessage(""); setError("");
    try {
      const prepared = pendingPreparedPhoto ?? await prepareForUpload(photo as File);
      if (!identityConfirmed && !pendingPreparedPhoto) {
        const check = await ownersApi.checkPhotoIdentity(ownerToken, selectedDog.id, prepared.blob, prepared.filename);
        setIdentityCheck(check);
        if (check.state === "needs_confirmation") {
          setPendingPreparedPhoto(prepared);
          setPhotoBusy(false);
          setPhotoMessage(check.message);
          return;
        }
      }
      const savedPhoto = await ownersApi.uploadPhoto(ownerToken, selectedDog.id, prepared.blob, prepared.filename, identityConfirmed);
      setAnalysisPhotoId(savedPhoto.id);
      setPhoto(null);
      setPendingPreparedPhoto(null);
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

  function cancelPhotoIdentityConfirmation() {
    setPendingPreparedPhoto(null);
    setIdentityCheck(null);
    setPhotoMessage("Photo upload cancelled. Choose another photo or try this one again.");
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

  async function refreshPassport() {
    const next = await ownersApi.passport(ownerToken, selectedDog.id);
    setPassport(next); setTimeline(next.timeline); setTimelineHasMore(next.timeline_has_more);
  }

  async function addMood(event: FormEvent) {
    event.preventDefault();
    if (!moodAt || moodBusy) return;
    setMoodBusy(true); setMoodMessage("");
    try {
      await ownersApi.addMood(ownerToken, selectedDog.id, { entry_at: new Date(moodAt).toISOString(), mood: moodValue, note: moodNote.trim() || null });
      setMoodNote("");
      const [page, nextPassport] = await Promise.all([ownersApi.moods(ownerToken, selectedDog.id), ownersApi.passport(ownerToken, selectedDog.id)]);
      setMoods(page.entries); setMoodOffset(page.next_offset); setMoodHasMore(page.has_more);
      setPassport(nextPassport); setTimeline(nextPassport.timeline); setTimelineHasMore(nextPassport.timeline_has_more);
      setMoodMessage("Mood observation saved to this pet's private timeline.");
    } catch (err) { setMoodMessage(err instanceof ApiError ? err.message : "The mood entry could not be saved. Please retry."); }
    finally { setMoodBusy(false); }
  }

  async function loadMoreMoods() {
    if (moodBusy) return;
    setMoodBusy(true);
    try { const page = await ownersApi.moods(ownerToken, selectedDog.id, moodOffset); setMoods((items) => [...items, ...page.entries]); setMoodOffset(page.next_offset); setMoodHasMore(page.has_more); }
    catch (err) { setMoodMessage(err instanceof ApiError ? err.message : "More mood history could not be loaded. Please retry."); }
    finally { setMoodBusy(false); }
  }

  async function saveVetSummary(event: FormEvent) {
    event.preventDefault(); if (!vetSummary.trim() || actionBusy) return;
    setActionBusy(true); setActionMessage("");
    try {
      await ownersApi.ownerVisitCompleted(ownerToken, selectedDog.id, { visit_at: new Date(vetVisitAt).toISOString(), original_text: vetSummary.trim(), treatment: vetTreatment.trim() || undefined, follow_up: vetFollowUp.trim() || undefined });
      setVetSummary(""); setVetTreatment(""); setVetFollowUp("");
      const [items, nextPassport] = await Promise.all([ownersApi.veterinaryRecords(ownerToken, selectedDog.id), ownersApi.passport(ownerToken, selectedDog.id)]);
      setVetRecords(items); setPassport(nextPassport); setTimeline(nextPassport.timeline); setTimelineHasMore(nextPassport.timeline_has_more);
      setActionMessage("Visit summary saved as an owner-entered, unverified record.");
    } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The visit summary could not be saved. Please retry."); }
    finally { setActionBusy(false); }
  }

  async function grantVet(event: FormEvent) {
    event.preventDefault(); if (!vetLoginId.trim() || actionBusy) return;
    setActionBusy(true); setActionMessage("");
    try { const grant = await ownersApi.grantVeterinarian(ownerToken, selectedDog.id, vetLoginId.trim()); setVetGrants((items) => [grant, ...items]); setVetLoginId(""); setActionMessage(`Access granted to ${grant.full_name}.`); }
    catch (err) { setActionMessage(err instanceof ApiError ? err.message : "Veterinarian access could not be granted. Please retry."); }
    finally { setActionBusy(false); }
  }

  async function revokeVet(grant: PrivateVeterinarianGrant) {
    if (actionBusy) return; setActionBusy(true); setActionMessage("");
    try { await ownersApi.revokeVeterinarian(ownerToken, selectedDog.id, grant.id); setVetGrants((items) => items.filter((item) => item.id !== grant.id)); setActionMessage(`Access removed for ${grant.full_name}.`); }
    catch (err) { setActionMessage(err instanceof ApiError ? err.message : "Veterinarian access could not be removed. Please retry."); }
    finally { setActionBusy(false); }
  }

  async function addEvent() { if (!eventSummary.trim() || actionBusy) return; setActionBusy(true); setActionMessage(""); try { await ownersApi.addCareEvent(ownerToken, selectedDog.id, { event_type: eventType, summary: eventSummary.trim() }); setEventSummary(""); await refreshPassport(); setActionMessage("Timeline note saved."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The timeline note could not be saved. Please try again."); } finally { setActionBusy(false); } }
  async function addReminder() { if (!reminderTitle.trim() || !reminderDue || actionBusy) return; setActionBusy(true); setActionMessage(""); try { await ownersApi.addReminder(ownerToken, selectedDog.id, { title: reminderTitle.trim(), due_at: new Date(reminderDue).toISOString() }); setReminderTitle(""); setReminderDue(""); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); setActionMessage("Reminder added."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The reminder could not be saved. Please try again."); } finally { setActionBusy(false); } }
  async function completeReminder(id: string, completed: boolean) { if (actionBusy) return; setActionBusy(true); setActionMessage(""); try { await ownersApi.completeReminder(ownerToken, selectedDog.id, id, completed); setPassport(await ownersApi.passport(ownerToken, selectedDog.id)); setActionMessage(completed ? "Reminder marked complete." : "Reminder reopened."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The reminder could not be updated. Please try again."); } finally { setActionBusy(false); } }
  async function createLostCase() { if (!lostMarkings.trim() || !lostArea.trim() || actionBusy) return; setActionBusy(true); setActionMessage(""); try { const created = await ownersApi.createLostCase(ownerToken, selectedDog.id, { public_markings: lostMarkings.trim(), general_area: lostArea.trim(), contact_method: "platform_relay", expires_at: lostExpiry ? new Date(lostExpiry).toISOString() : undefined }); setLostCases([created, ...lostCases]); setLostMarkings(""); setLostArea(""); setLostExpiry(""); setActionMessage("Limited lost-dog alert published."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The lost-dog alert could not be published. Please try again."); } finally { setActionBusy(false); } }
  async function updateLostCase(caseId: string, status: string) { if (actionBusy) return; setActionBusy(true); setActionMessage(""); try { const updated = await ownersApi.updateLostCase(ownerToken, caseId, { status }); setLostCases(lostCases.map((item) => item.id === caseId ? updated : item)); setActionMessage(status === "recovered" ? "Lost-dog alert marked recovered." : "Lost-dog alert updated."); } catch (err) { setActionMessage(err instanceof ApiError ? err.message : "The lost-dog alert could not be updated. Please try again."); } finally { setActionBusy(false); } }

  return <div className="registry-page private-dog-page" data-editing={editing}>
    <nav className="pet-profile-shortcuts" aria-label="Pet profile sections">
      {[['⌂', 'Details'], ['◎', 'Photos'], ['↺', 'Timeline'], ['✚', 'Care'], ['⏰', 'Reminders'], ['⌁', 'Missing']].map(([icon, label], index) => <button key={label} type="button" onClick={() => document.querySelectorAll<HTMLElement>('.private-dog-section')[index]?.scrollIntoView({ behavior: 'smooth', block: 'start' })}><span aria-hidden="true">{icon}</span><small>{label}</small></button>)}
    </nav>
    <LoadingStatus active={actionBusy} title="Saving your pet’s record" detail="Your changes are being saved. Please keep this page open." variant="inline" />
    {actionMessage && <p className="registry-message" role="status">{actionMessage}</p>}
    <header className="private-dog-hero"><div className="private-dog-hero-copy"><p className="eyebrow">Pet dog passport</p><h1>{dog.name}</h1><p>Private to you and invited caregivers. Nothing here is published to the street-dog registry.</p><div className="private-dog-hero-meta"><span>{dog.breed || "Breed not confirmed"}</span><span>{dog.date_of_birth ? `Born ${dog.date_of_birth}` : "Birthday not added"}</span></div></div><div className="private-dog-hero-photo">{primaryPhoto && photoPreviews[primaryPhoto.id] ? <img src={photoPreviews[primaryPhoto.id]} alt={`${dog.name}, primary pet photo`} /> : <div className="private-dog-hero-placeholder" aria-label="No primary pet photo">Add a pet photo</div>}<button className="btn btn-secondary" type="button" onClick={() => document.getElementById("private-dog-photo")?.focus()}>Replace photo</button></div></header>
    <section className="registry-tool-card private-dog-section pet-details-summary"><div className="private-dog-section-heading"><div><h2>Pet details</h2><p className="muted">Your saved profile information.</p></div></div><div className="pet-details-grid"><span><strong>Birthday</strong>{birthday || "Not added"}</span><span><strong>Breed</strong>{breed || "Not confirmed"}</span><span><strong>Sex</strong>{sex || "Not added"}</span><span><strong>Weight</strong>{weight ? `${weight} kg` : "Not added"}</span><span className="private-dog-wide-field"><strong>Allergies</strong>{allergies || "None recorded"}</span><span className="private-dog-wide-field"><strong>Medical details</strong>{medicalConditions || "None recorded"}</span></div><button className="btn btn-secondary pet-details-edit-button" type="button" onClick={() => setEditing(true)}>Edit details</button></section>
    <section className="registry-tool-card private-dog-section pet-details-editor"><h2>Edit pet details</h2><form className="private-dog-details-form" onSubmit={(event) => void save(event)}><label className="field"><span className="field-label">Name</span><input className="field-input" value={name} onChange={(event) => setName(event.target.value)} required /></label><label className="field"><span className="field-label">Birthday</span><input className="field-input" type="date" value={birthday} onChange={(event) => setBirthday(event.target.value)} /></label><label className="field"><span className="field-label">Breed <span className="muted">(optional)</span></span><input className="field-input" value={breed} onChange={(event) => setBreed(event.target.value)} placeholder="Known breed or mix" /></label><label className="field"><span className="field-label">Sex <span className="muted">(optional)</span></span><input className="field-input" value={sex} onChange={(event) => setSex(event.target.value)} placeholder="e.g. female" /></label><label className="field"><span className="field-label">Weight in kg <span className="muted">(optional)</span></span><input className="field-input" type="number" min="0" step="0.1" value={weight} onChange={(event) => setWeight(event.target.value)} /></label><label className="field private-dog-wide-field"><span className="field-label">Allergies</span><textarea className="field-input" value={allergies} onChange={(event) => setAllergies(event.target.value)} placeholder="Known allergies or sensitivities" /></label><label className="field private-dog-wide-field"><span className="field-label">Medical details</span><textarea className="field-input" value={medicalConditions} onChange={(event) => setMedicalConditions(event.target.value)} placeholder="Diagnoses, ongoing conditions, or important history" /></label><div className="flow-actions private-dog-wide-field"><button className="btn btn-primary" type="submit">Save pet details</button><button className="btn btn-secondary" type="button" onClick={() => { setName(selectedDog.name); setBirthday(selectedDog.date_of_birth ?? ""); setBreed(selectedDog.breed ?? ""); setSex(selectedDog.sex ?? ""); setWeight(selectedDog.weight_kg?.toString() ?? ""); setAllergies(selectedDog.allergies ?? ""); setMedicalConditions(selectedDog.medical_conditions ?? ""); setEditing(false); }}>Cancel</button></div></form></section>
    <section className="registry-tool-card private-dog-section"><h2>Photos and AI observations</h2><p className="muted">Every saved pet photo is analyzed for breed clues and visible appearance observations. These are advisory, not a diagnosis. Each upload is also compared with this pet’s existing reference photos.</p><PhotoCapture id="private-dog-photo" file={photo} onChange={(next) => { setPhoto(next); setPendingPreparedPhoto(null); setIdentityCheck(null); setPhotoMessage(""); }} alt="Pet photo preview" title="Pet photo" help="Take a new photo or choose a file. The saved copy is rewritten without original metadata." /><LoadingStatus active={photoBusy || analysisBusy} title={photoBusy ? "Checking and saving pet photo" : "Analyzing pet photo"} detail={analysisStage || "Comparing identity, then checking breed clues, coat, posture, and image quality."} />{identityCheck?.state === "needs_confirmation" && <div className="identity-confirmation" role="alert" aria-live="assertive"><strong>Check this photo before saving</strong><p>{identityCheck.message}</p><small>The comparison is advisory and can be wrong. You decide whether to keep it in {dog.name}’s private profile.</small><div className="flow-actions"><button className="btn btn-primary" type="button" onClick={() => void uploadPhoto(true)} disabled={photoBusy}>Yes, upload it</button><button className="btn btn-secondary" type="button" onClick={cancelPhotoIdentityConfirmation} disabled={photoBusy}>Cancel</button></div></div>}<button className="btn btn-primary" type="button" disabled={(!photo && !pendingPreparedPhoto) || photoBusy || analysisBusy || identityCheck?.state === "needs_confirmation"} onClick={() => void uploadPhoto()}>{photoBusy ? "Checking photo…" : analysisBusy ? "Analyzing photo…" : "Save and analyze photo"}</button>{photoMessage && <p className="registry-message" role="status">{photoMessage}</p>}{analysis?.packet && <div className="private-analysis-result" aria-live="polite"><strong>Latest AI observations</strong><span>Breed clue: {analysis.packet.breed_prediction?.top_1?.breed ?? "Not enough evidence"}</span><span>Coat: {analysis.packet.appearance?.coat_pattern ?? "Not recorded"} · {analysis.packet.appearance?.coat_length ?? "length unknown"}</span><span>Decision: {analysis.packet.breed_prediction?.decision ?? "insufficient evidence"}</span><small>AI-generated observations are unconfirmed and should be reviewed with a veterinarian where relevant.</small><div className="breed-confirmation"><label className="field"><span className="field-label">Your breed confirmation (optional)</span><input className="field-input" value={breedConfirmation} onChange={(event) => setBreedConfirmation(event.target.value)} placeholder="Confirm, correct, or leave uncertain" /></label><button className="btn btn-secondary" type="button" onClick={() => void confirmBreed()}>Save breed decision</button></div></div>}<div className="private-photo-gallery" aria-label="Pet photo gallery">{passport?.photos.map((item) => <article className="private-photo-card" key={item.id}>{photoPreviews[item.id] ? <img src={photoPreviews[item.id]} alt={`${dog.name} pet photo`} /> : <div className="private-photo-placeholder">Loading private photo…</div>}<div><strong>{item.is_primary ? "Primary photo" : "Pet photo"}</strong><span>AI status: {item.analysis.state}</span><span className={`photo-identity-state photo-identity-${item.identity_check.state}`}>{item.identity_check.state === "no_reference" ? "Visual reference established" : item.identity_check.state === "consistent" ? "Identity check: consistent" : item.identity_check.state === "needs_confirmation" ? item.identity_check.user_confirmed ? "Identity check: uploaded after confirmation" : "Identity check: needs review" : "Identity check: unavailable"}</span>{item.analysis.ai_breed && <span>AI clue: {item.analysis.ai_breed}</span>}{item.analysis.owner_confirmed_breed && <span>Owner confirmed: {item.analysis.owner_confirmed_breed}</span>}{!item.is_primary && <button className="btn btn-secondary" type="button" onClick={() => void setPrimaryPhoto(item.id)}>Use as primary</button>}</div></article>)}</div></section>
    <section className="registry-tool-card private-dog-section pet-timeline-section" aria-labelledby="pet-timeline-heading"><h2 id="pet-timeline-heading">Timeline</h2><p className="muted">The three newest records for {dog.name}. Open the full timeline for every saved entry.</p><form className="auth-form" onSubmit={(event) => { event.preventDefault(); void addEvent(); }}><label className="field"><span className="field-label">Care event</span><input className="field-input" value={eventType} onChange={(event) => setEventType(event.target.value)} placeholder="e.g. Walk, grooming, or care note" /></label><label className="field"><span className="field-label">What happened?</span><textarea className="field-input" value={eventSummary} onChange={(event) => setEventSummary(event.target.value)} required /></label><button className="btn btn-primary" type="submit" disabled={actionBusy}>{actionBusy ? "Saving…" : "Add care event"}</button></form><div className="registry-timeline-filters pet-timeline-filters" role="group" aria-label="Filter recent pet timeline">{[["all", "All"], ["photos", "Photos"], ["care", "Care"], ["ai", "AI"], ["mood", "Mood"], ["veterinary", "Veterinary"]].map(([key, label]) => <button key={key} type="button" className={timelineFilter === key ? "active" : undefined} aria-pressed={timelineFilter === key} onClick={() => setTimelineFilter(key)}>{label}</button>)}</div>{filteredTimeline.length ? <div className="registry-timeline-list">{filteredTimeline.slice(0, 3).map((item) => <article className="registry-timeline-card pet-timeline-card" key={`${item.kind}-${item.id}-${item.occurred_at}`}><div className="registry-timeline-card-heading"><strong>{item.title}</strong><time dateTime={item.occurred_at}>{item.occurred_at.length === 10 ? new Date(`${item.occurred_at}T12:00:00`).toLocaleDateString() : new Date(item.occurred_at).toLocaleString()}</time></div>{item.kind === "photo" && item.photo_id && photoPreviews[item.photo_id] && <img className="pet-timeline-photo" src={photoPreviews[item.photo_id]} alt={`${dog.name} saved on ${new Date(item.occurred_at).toLocaleDateString()}`} />}{item.summary && <p>{item.summary}</p>}<small className="pet-timeline-provenance">{item.author_role && <>{item.author_role}{item.author_name ? `: ${item.author_name}` : ""} · </>}{item.source.replaceAll("_", " ")} · {item.verification_status.replaceAll("_", " ")} · {item.visibility}</small></article>)}</div> : <p className="registry-empty">{timeline.length ? "No entries in this timeline filter yet." : "Your pet timeline is empty. Add a care event, photo, or mood observation to begin."}</p>}{(filteredTimeline.length > 3 || timelineHasMore) && <Link className="btn btn-secondary timeline-more-button" to={`/my-dogs/${dog.id}/timeline`}>View full timeline</Link>}</section>
    <section className="registry-tool-card private-dog-section pet-veterinary-section" aria-labelledby="pet-veterinary-heading">
      <h2 id="pet-veterinary-heading">Veterinary care</h2>
      <p className="muted">Keep veterinarian reports separate from your own notes. Owner summaries are saved in your words and are not verified diagnoses.</p>
      {vetRecords.length ? <div className="private-vet-record-list">{vetRecords.map((record) => <article className="registry-list-item" key={record.id}><strong>{record.record_type === "owner_visit_summary" ? "Owner visit summary" : "Veterinary report"}</strong><p>{record.original_text}</p>{record.treatment && <p><b>Treatment:</b> {record.treatment}</p>}{record.follow_up && <p><b>Follow-up:</b> {record.follow_up}</p>}<small>{new Date(record.visit_at).toLocaleString()} · {record.author_role}{record.author_name ? `: ${record.author_name}` : ""} · {record.source.replaceAll("_", " ")} · {record.verification_status.replaceAll("_", " ")}</small></article>)}</div> : <p className="registry-empty">No private veterinary reports or visit summaries yet.</p>}
      {passport?.permissions.is_owner ? <>
        <h3>Vet visit completed</h3>
        <form className="auth-form" onSubmit={(event) => void saveVetSummary(event)}>
          <label className="field"><span className="field-label">Visit date and time</span><input className="field-input" type="datetime-local" value={vetVisitAt} onChange={(event) => setVetVisitAt(event.target.value)} required /></label>
          <label className="field"><span className="field-label">What did the veterinarian say, find, or ask you to monitor?</span><textarea className="field-input" value={vetSummary} onChange={(event) => setVetSummary(event.target.value)} maxLength={5000} required /></label>
          <label className="field"><span className="field-label">Treatment or medication given <span className="muted">(optional)</span></span><textarea className="field-input" value={vetTreatment} onChange={(event) => setVetTreatment(event.target.value)} maxLength={3000} /></label>
          <label className="field"><span className="field-label">Follow-up guidance <span className="muted">(optional)</span></span><textarea className="field-input" value={vetFollowUp} onChange={(event) => setVetFollowUp(event.target.value)} maxLength={3000} /></label>
          <button className="btn btn-primary" type="submit" disabled={actionBusy}>{actionBusy ? "Saving visit summary…" : "Save visit summary"}</button>
        </form>
        <h3>Veterinarian access</h3><p className="muted">The veterinarian must create an account first. Grant access using their login ID; they can then view this pet’s private veterinary history and add reports. You can remove access at any time.</p>
        <form className="auth-form" onSubmit={(event) => void grantVet(event)}><label className="field"><span className="field-label">Veterinarian login ID</span><input className="field-input" value={vetLoginId} onChange={(event) => setVetLoginId(event.target.value)} minLength={3} maxLength={64} required /></label><button className="btn btn-secondary" type="submit" disabled={actionBusy}>{actionBusy ? "Updating access…" : "Grant veterinarian access"}</button></form>
        {vetGrants.map((grant) => <article className="registry-list-item" key={grant.id}><strong>{grant.full_name}</strong><p>{grant.login_id} · access granted {new Date(grant.granted_at).toLocaleDateString()}</p><button className="btn btn-secondary" type="button" onClick={() => void revokeVet(grant)} disabled={actionBusy}>Remove access</button></article>)}
        <p><Link to="/veterinarian-portal">Open veterinarian workspace</Link></p>
      </> : <p className="muted">You can review this history as an invited caregiver. Only the pet owner can record an owner visit summary or grant/revoke veterinarian access.</p>}
    </section>
    <section className="registry-tool-card private-dog-section mood-history-section" aria-labelledby="mood-heading"><h2 id="mood-heading">Mood tracking</h2><p className="muted">Record what you observed. The app does not infer mood from photos or treat these labels as a diagnosis.</p><form className="private-mood-form" onSubmit={(event) => void addMood(event)}><label className="field"><span className="field-label">Observed date and time</span><input className="field-input" type="datetime-local" value={moodAt} onChange={(event) => setMoodAt(event.target.value)} required /></label><label className="field"><span className="field-label">Mood</span><select className="field-input" value={moodValue} onChange={(event) => setMoodValue(event.target.value)}>{MOOD_OPTIONS.map((option) => <option value={option.key} key={option.key}>{option.label}</option>)}</select></label><label className="field private-mood-note"><span className="field-label">Optional note</span><textarea className="field-input" value={moodNote} onChange={(event) => setMoodNote(event.target.value)} maxLength={500} placeholder="What did you notice?" /></label><button className="btn btn-primary" type="submit" disabled={moodBusy}>{moodBusy ? "Saving mood…" : "Save mood observation"}</button></form>{moodMessage && <p className="registry-message" role="status">{moodMessage}</p>}{moods.length ? <div className="mood-history-list" aria-label="Mood history">{moods.map((entry) => <article className="mood-history-row" key={entry.id}><time className="mood-history-date" dateTime={entry.entry_at}>{entry.time_precision === "date" ? new Date(`${entry.entry_at}T12:00:00`).toLocaleDateString() : new Date(entry.entry_at).toLocaleString()}</time><strong className="mood-history-value">{moodLabel(entry.mood as typeof MOOD_OPTIONS[number]["key"])}</strong>{entry.note && <span className="mood-history-note">{entry.note}</span>}<small>{entry.source.replaceAll("_", " ")} · {entry.verification_status.replaceAll("_", " ")}</small></article>)}</div> : <p className="registry-empty">No mood observations yet.</p>}{moodHasMore && <button className="btn btn-secondary" type="button" onClick={() => void loadMoreMoods()} disabled={moodBusy}>{moodBusy ? "Loading moods…" : "Load more mood history"}</button>}<h3 className="mood-chart-heading">Mood history over time</h3><MoodHistoryChart entries={moods} /></section>
    <section className="registry-tool-card private-dog-section"><h2>Reminders</h2><p className="muted">Use reminders for vaccines, medication, grooming, or appointments.</p><form className="private-dog-reminder-form" onSubmit={(event) => { event.preventDefault(); void addReminder(); }}><input className="field-input" value={reminderTitle} onChange={(event) => setReminderTitle(event.target.value)} placeholder="Reminder title" required /><input className="field-input" type="datetime-local" value={reminderDue} onChange={(event) => setReminderDue(event.target.value)} required /><button className="btn btn-primary" type="submit">Add reminder</button></form>{passport?.reminders.length ? <div className="reminder-list">{passport.reminders.map((reminder) => <label className={`reminder-row${reminder.completed_at ? " is-complete" : ""}`} key={reminder.id}><input type="checkbox" checked={Boolean(reminder.completed_at)} onChange={(event) => void completeReminder(reminder.id, event.target.checked)} /><span className="reminder-row-copy"><strong>{reminder.title}</strong><small>{reminder.completed_at ? `Completed ${new Date(reminder.completed_at).toLocaleString()}` : `Due ${new Date(reminder.due_at).toLocaleString()}`}</small></span><span className="reminder-row-state">{reminder.completed_at ? "Done" : "Open"}</span></label>)}</div> : <p className="registry-empty">No reminders yet. Add one for the next care task.</p>}</section>
    <section className="registry-tool-card private-dog-section assistant-entry-card"><div><p className="eyebrow">Private care support</p><h2>Ask the AI care assistant</h2><p className="muted">Ask questions about {dog.name}. The assistant can use this pet’s saved medical details and recent private records, while staying observation-only and non-diagnostic.</p></div><Link className="btn btn-primary" to={`/triage?privateDogId=${selectedDog.id}`}>Ask about {dog.name}</Link></section>
    <section className="registry-tool-card private-dog-section lost-dog-section"><div className="private-dog-section-heading"><div><h2>Lost dog</h2><p className="muted">Publish only a limited alert if {dog.name} is missing.</p></div><button className="btn btn-secondary lost-dog-trigger" type="button" onClick={() => setLostOpen((open) => !open)}>{lostOpen ? "Close details" : activeLostCase ? "Manage alert" : "Dog missing"}</button></div>{activeLostCase && !lostOpen && <p className="registry-message">Current alert: {activeLostCase.status} · {activeLostCase.general_area}</p>}{lostOpen && <div className="lost-dog-details">{lostCases.map((item) => <article className="registry-list-item" key={item.id}><strong>{item.status}</strong><p>{item.general_area} · contact through {item.contact_method}</p>{item.status === "active" && <><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "paused")}>Pause</button><button className="btn btn-secondary" type="button" onClick={() => void updateLostCase(item.id, "recovered")}>Mark recovered</button></>}</article>)}{!lostCases.some((item) => item.status === "active" || item.status === "paused") && <form className="auth-form" onSubmit={(event) => { event.preventDefault(); void createLostCase(); }}><textarea className="field-input" value={lostMarkings} onChange={(event) => setLostMarkings(event.target.value)} placeholder="Public identifying markings" required /><input className="field-input" value={lostArea} onChange={(event) => setLostArea(event.target.value)} placeholder="General area, not an exact address" required /><input className="field-input" type="datetime-local" value={lostExpiry} onChange={(event) => setLostExpiry(event.target.value)} /><button className="btn btn-primary" type="submit">Publish limited lost alert</button></form>}</div>}</section>
    <button className="btn btn-secondary" type="button" onClick={() => navigate("/my-dogs")}>Back to My Dogs</button>
  </div>;
}
