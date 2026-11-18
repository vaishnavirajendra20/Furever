import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { CareEscalationPanel } from "../components/CareEscalationPanel";
import { api, ApiError } from "../lib/api";
import type { RegistryCareSummary, RegistryHealthObservation, RegistryProfile } from "../lib/api";
import { useAuth } from "../hooks/useAuth";

function Provenance({ source, verification }: { source: string; verification: string }) {
  return <span className={`registry-provenance registry-provenance-${verification}`}>{verification} · {source}</span>;
}

function label(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function RegistryProfilePage() {
  const { dogId = "" } = useParams();
  const { token } = useAuth();
  const [profile, setProfile] = useState<RegistryProfile>();
  const [careSummary, setCareSummary] = useState<RegistryCareSummary>();
  const [careSummaryUnavailable, setCareSummaryUnavailable] = useState(false);
  const [message, setMessage] = useState("");
  const [reviewing, setReviewing] = useState("");
  const [timelineFilter, setTimelineFilter] = useState<"all" | "community" | "ai" | "veterinary">("all");
  const [following, setFollowing] = useState(() => Boolean(dogId && localStorage.getItem(`furever-follow-${dogId}`)));
  const [followBusy, setFollowBusy] = useState(false);
  const [trackingLink, setTrackingLink] = useState<string | null>(null);

  useEffect(() => {
    if (!dogId) return;
    api.registryProfile(dogId).then(setProfile).catch((error: unknown) => {
      setMessage(error instanceof ApiError ? error.message : "This care passport could not be loaded.");
    });
    api.registryCareSummary(dogId).then(setCareSummary).catch(() => {
      // Keep a safe, actionable fallback visible when the summary service is offline.
      setCareSummaryUnavailable(true);
    });
  }, [dogId]);

  if (message) return <div className="registry-page"><p className="registry-message" role="alert">{message}</p><Link to="/registry">Back to registry</Link></div>;
  if (!profile) return <div className="registry-page" role="status" aria-live="polite">
    <p>Loading care passport…</p>
    <div className="passport-skeleton" aria-hidden="true">
      <div className="passport-skeleton-hero"><span /><span /></div>
      <div className="passport-skeleton-section"><span /><span /><span /></div>
    </div>
  </div>;

  const { dog } = profile;
  const filteredTimeline = profile.timeline.filter((item) => {
    if (timelineFilter === "all") return true;
    if (timelineFilter === "community") return item.kind === "sighting" || item.kind === "care_event";
    if (timelineFilter === "ai") return item.kind === "health_observation" || item.kind === "assistant_check";
    return item.kind === "veterinary_visit";
  });
  const reviewObservation = async (
    observation: RegistryHealthObservation,
    action: "confirm" | "dispute" | "resolve" | "escalate_vet" | "escalate_rescue",
  ) => {
    if (!token) {
      setMessage("Sign in before confirming, disputing, or escalating an observation.");
      return;
    }
    setReviewing(`${observation.id}:${action}`);
    setMessage("");
    try {
      const result = await api.reviewRegistryHealthObservation(observation.id, action, token);
      setProfile((current) => current ? {
        ...current,
        health_observations: current.health_observations.map((item) =>
          item.id === observation.id ? result.observation : item,
        ),
      } : current);
    } catch (error: unknown) {
      setMessage(error instanceof ApiError ? error.message : "That observation could not be updated.");
    } finally {
      setReviewing("");
    }
  };

  const followDog = async () => {
    if (!dogId || following) return;
    setFollowBusy(true);
    setMessage("");
    try {
      const result = await api.followRegistryDog(dogId);
      localStorage.setItem(`furever-follow-${dogId}`, result.tracking_token);
      setTrackingLink(`${window.location.origin}/registry/follows/${encodeURIComponent(result.tracking_token)}`);
      setFollowing(true);
      setMessage("You are now following this street dog. Save the tracking link to manage it on another device.");
    } catch (error: unknown) {
      setMessage(error instanceof ApiError ? error.message : "This street dog could not be followed right now.");
    } finally {
      setFollowBusy(false);
    }
  };

  return (
    <div className="registry-page">
      <Link className="registry-back" to="/registry">← Back to registry</Link>
      <header className="registry-profile-hero">
        <div>
          <p className="eyebrow">Shared care passport</p>
          <h1>{dog.display_name || "Unnamed community dog"}</h1>
          <p className="registry-code">{dog.public_code} · {dog.status}</p>
        </div>
        <div className="registry-profile-actions">
          <Link className="registry-primary-link" to={`/registry/dogs/${dog.id}/chat`}>Ask the care assistant</Link>
          <Link className="registry-secondary-link" to={`/report?workflow=existing&code=${dog.public_code}`}>Add sighting</Link>
          <button className="registry-secondary-link" type="button" disabled={following || followBusy} onClick={() => void followDog()}>{followBusy ? "Following…" : following ? "Following this dog" : "Follow this dog"}</button>
          {trackingLink && <a className="registry-inline-link" href={trackingLink}>Manage tracking link</a>}
        </div>
      </header>
      {careSummary && <CareEscalationPanel summary={careSummary} dogId={dog.id} />}
      {careSummaryUnavailable && !careSummary && (
        <section className="registry-escalation registry-escalation-low" aria-labelledby="offline-care-heading">
          <p className="eyebrow">Care action</p>
          <h2 id="offline-care-heading">Care contacts are temporarily unavailable</h2>
          <p>
            The live escalation summary could not be loaded. This does not change the observation or establish a diagnosis.
            If the dog appears seriously unwell or unsafe to approach, contact a local veterinarian or animal-welfare team now.
          </p>
          <div className="registry-escalation-actions">
            <Link className="registry-primary-link" to={`/registry/dogs/${dog.id}/chat`}>Open care assistant</Link>
            <Link className="registry-secondary-link" to={`/report?workflow=existing&code=${encodeURIComponent(dog.public_code)}`}>Report to rescue team</Link>
          </div>
        </section>
      )}
      <section className="registry-facts" aria-label="Dog facts">
        <div><span>Known as</span><strong>{profile.aliases.map((item) => item.alias).join(", ") || "Not recorded"}</strong></div>
        <div><span>Visible marks</span><strong>{dog.distinguishing_marks || "Not recorded"}</strong></div>
        <div><span>Sterilisation</span><strong>{dog.sterilization_status}</strong></div>
        <div><span>Vaccination</span><strong>{dog.vaccination_status}</strong></div>
      </section>
      <section className="registry-section" aria-labelledby="timeline-heading">
        <div className="registry-section-heading">
          <div>
            <h2 id="timeline-heading">Care timeline</h2>
            <p className="registry-help">Records are ordered by date. Labels show whether each item came from the community, AI observation, or veterinary history.</p>
          </div>
          <div className="registry-timeline-filters" role="group" aria-label="Filter care timeline">
            {(["all", "community", "ai", "veterinary"] as const).map((filter) => (
              <button key={filter} type="button" className={timelineFilter === filter ? "active" : undefined} aria-pressed={timelineFilter === filter} onClick={() => setTimelineFilter(filter)}>
                {label(filter)}
              </button>
            ))}
          </div>
        </div>
        {filteredTimeline.length === 0 ? <p className="registry-empty">No records match this provenance filter.</p> : (
          <div className="registry-timeline-list">
            {filteredTimeline.map((item, index) => (
              <article className="registry-timeline-card" key={`${item.kind}-${item.occurred_at}-${index}`}>
                <div className="registry-timeline-card-heading">
                  <div><strong>{item.title}</strong><span>{new Date(item.occurred_at).toLocaleDateString()}</span></div>
                  <Provenance source={item.source} verification={item.verification_status} />
                </div>
                <p>{item.summary}</p>
                {item.issue_status && <span className="registry-health-meta">Concern status: {label(item.issue_status)}</span>}
                {item.photo_url && <a className="registry-inline-link" href={item.photo_url}>View evidence photo</a>}
              </article>
            ))}
          </div>
        )}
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
          {profile.ai_observations.map((item) => <article className="registry-history-card registry-history-ai" key={item.id}><strong>Care assistant check</strong><p>Questions answered · {label(item.urgency)} urgency</p><Provenance source={item.source} verification={item.verification_status} /></article>)}
        </div>}
      </section>
      <section className="registry-section" aria-labelledby="visible-health-heading">
        <div>
          <h2 id="visible-health-heading">Visible health observations</h2>
          <p className="registry-help">These are image-based observations, not diagnoses. A vet or rescue team should assess serious concerns.</p>
        </div>
        {profile.health_observations.length === 0 ? <p>No image-based health observations recorded yet.</p> : (
          <div className="registry-health-list">
            {profile.health_observations.map((observation) => {
              const busy = reviewing.startsWith(`${observation.id}:`);
              return (
                <article className={`registry-health-card registry-health-${observation.urgency}`} key={observation.id}>
                  <div className="registry-health-heading">
                    <div>
                      <strong>{observation.present ? `Visible ${label(observation.sign)}` : `No reliable ${label(observation.sign)} finding`}</strong>
                      <span>{new Date(observation.observed_at).toLocaleDateString()} · {label(observation.extent)}</span>
                    </div>
                    <span className="registry-health-urgency">{label(observation.urgency)}</span>
                  </div>
                  {observation.evidence_note && <p>{observation.evidence_note}</p>}
                  {observation.location && <span className="registry-health-meta">Location: {observation.location}</span>}
                  {observation.comparison && <p className="registry-health-meta">
                    Compared with the previous observation of this sign: {observation.comparison.state}.
                    {observation.comparison.confidence_delta !== null && ` Confidence change ${observation.comparison.confidence_delta > 0 ? "+" : ""}${observation.comparison.confidence_delta}.`}
                  </p>}
                  {observation.comparison && <div className="registry-before-after" aria-label="Before and after observation photos">
                    <figure><img src={observation.comparison.previous_evidence_photo_url} alt="Previous observation photo" /><figcaption>Previous</figcaption></figure>
                    <figure><img src={observation.evidence_photo_url} alt="Current observation photo" /><figcaption>Current</figcaption></figure>
                  </div>}
                  <div className="registry-health-meta">
                    <span>{label(observation.verification_status)}</span>
                    <span>{label(observation.issue_status)}</span>
                    <span>{label(observation.escalation_state)}</span>
                  </div>
                  {observation.present && <div className="registry-health-actions">
                    <button type="button" className="registry-secondary-link" disabled={busy} onClick={() => reviewObservation(observation, "confirm")}>Confirm observed</button>
                    <button type="button" className="registry-secondary-link" disabled={busy} onClick={() => reviewObservation(observation, "dispute")}>Dispute</button>
                    <button type="button" className="registry-secondary-link" disabled={busy} onClick={() => reviewObservation(observation, "escalate_vet")}>Suggest vet contact</button>
                  </div>}
                  {observation.present && <a className="registry-inline-link" href={observation.evidence_photo_url}>View source photo</a>}
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
