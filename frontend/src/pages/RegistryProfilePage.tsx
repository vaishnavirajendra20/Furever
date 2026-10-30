import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, ApiError } from "../lib/api";
import type { RegistryProfile } from "../lib/api";

function Provenance({ source, verification }: { source: string; verification: string }) {
  return <span className={`registry-provenance registry-provenance-${verification}`}>{verification} · {source}</span>;
}

export function RegistryProfilePage() {
  const { dogId = "" } = useParams();
  const [profile, setProfile] = useState<RegistryProfile>();
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!dogId) return;
    api.registryProfile(dogId).then(setProfile).catch((error: unknown) => {
      setMessage(error instanceof ApiError ? error.message : "This care passport could not be loaded.");
    });
  }, [dogId]);

  if (message) return <div className="registry-page"><p className="registry-message" role="alert">{message}</p><Link to="/registry">Back to registry</Link></div>;
  if (!profile) return <div className="registry-page"><p>Loading care passport…</p></div>;

  const { dog } = profile;
  return (
    <div className="registry-page">
      <Link className="registry-back" to="/registry">← Back to registry</Link>
      <header className="registry-profile-hero">
        <div>
          <p className="eyebrow">Shared care passport</p>
          <h1>{dog.display_name || "Unnamed community dog"}</h1>
          <p className="registry-code">{dog.public_code} · {dog.status}</p>
        </div>
        <Link className="registry-primary-link" to={`/report?workflow=existing&code=${dog.public_code}`}>Add sighting</Link>
      </header>
      <section className="registry-facts" aria-label="Dog facts">
        <div><span>Known as</span><strong>{profile.aliases.map((item) => item.alias).join(", ") || "Not recorded"}</strong></div>
        <div><span>Visible marks</span><strong>{dog.distinguishing_marks || "Not recorded"}</strong></div>
        <div><span>Sterilisation</span><strong>{dog.sterilization_status}</strong></div>
        <div><span>Vaccination</span><strong>{dog.vaccination_status}</strong></div>
      </section>
      <section className="registry-section"><h2>Recent sightings</h2>
        {profile.sightings.length === 0 ? <p>No sightings recorded yet.</p> : profile.sightings.map((item) => <article className="registry-timeline-item" key={item.id}><strong>{item.location_label || "Location withheld"}</strong><span>{new Date(item.observed_at).toLocaleDateString()}</span><p>{item.notes || "Community sighting"}</p><Provenance source={item.source} verification={item.verification_status} /></article>)}
      </section>
      <section className="registry-section"><h2>Reference photos</h2>
        {profile.photos.length === 0 ? <p>No reference photos recorded yet.</p> : <div className="registry-photo-grid">
          {profile.photos.map((photo) => <figure className="registry-photo-card" key={photo.id}><img src={photo.url} alt={`Reference photo for ${dog.display_name || dog.public_code}`} /><figcaption><span>{photo.verification_status}</span><small>{new Date(photo.created_at).toLocaleDateString()}</small></figcaption></figure>)}
        </div>}
        <p className="registry-help">These are privacy-clean copies used to compare future sightings. The same photo may be uploaded again for a follow-up check.</p>
      </section>
      <section className="registry-section"><h2>Care history</h2>
        {profile.veterinary_history.length === 0 && profile.care_events.length === 0 && profile.ai_observations.length === 0 ? <p>No care records recorded yet.</p> : <div className="registry-history-grid">
          {profile.veterinary_history.map((item) => <article className="registry-history-card" key={item.id}><strong>Veterinary visit</strong><p>{item.diagnosis || "Visit recorded"}</p><span>{item.clinic_name || "Clinic not recorded"}</span><Provenance source={item.source} verification={item.verification_status} /></article>)}
          {profile.care_events.map((item) => <article className="registry-history-card" key={item.id}><strong>{item.event_type}</strong><p>{item.summary}</p><Provenance source={item.source} verification={item.verification_status} /></article>)}
          {profile.ai_observations.map((item) => <article className="registry-history-card registry-history-ai" key={item.id}><strong>AI observation</strong><p>Possible concern: {item.urgency} urgency</p><Provenance source={item.source} verification={item.verification_status} /></article>)}
        </div>}
      </section>
    </div>
  );
}
