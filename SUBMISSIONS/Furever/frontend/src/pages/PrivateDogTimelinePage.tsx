import { useEffect, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { ApiError } from "../lib/api";
import { ownersApi, type PrivateDogProfile, type PrivateTimelineEntry } from "../lib/ownersApi";

const OWNER_TOKEN = "furever-owner-token";
const FILTERS = [["all", "All"], ["photo", "Photos"], ["care", "Care"], ["ai", "AI"], ["mood", "Mood"], ["veterinary", "Veterinary"]] as const;

function matchesFilter(item: PrivateTimelineEntry, filter: string): boolean {
  if (filter === "all") return true;
  if (filter === "photo") return item.kind === "photo";
  if (filter === "care") return item.kind === "care_event" || item.kind === "medication";
  if (filter === "ai") return item.kind.startsWith("ai_") || item.kind === "assistant_check";
  if (filter === "mood") return item.kind === "mood";
  return item.kind === "veterinary_visit" || item.kind === "veterinary_report" || item.kind === "owner_vet_summary";
}

function TimelineEntry({ item }: { item: PrivateTimelineEntry }) {
  return <article className="registry-timeline-card pet-timeline-card">
    <div className="registry-timeline-card-heading"><strong>{item.title}</strong><time dateTime={item.occurred_at}>{item.occurred_at.length === 10 ? new Date(`${item.occurred_at}T12:00:00`).toLocaleDateString() : new Date(item.occurred_at).toLocaleString()}</time></div>
    {item.summary && <p>{item.summary}</p>}
    <small className="pet-timeline-provenance">{item.author_role && <>{item.author_role}{item.author_name ? `: ${item.author_name}` : ""} · </>}{item.source.replaceAll("_", " ")} · {item.verification_status.replaceAll("_", " ")} · {item.visibility}</small>
  </article>;
}

export function PrivateDogTimelinePage() {
  const { dogId = "" } = useParams();
  const token = localStorage.getItem(OWNER_TOKEN);
  const [dog, setDog] = useState<PrivateDogProfile | null>(null);
  const [timeline, setTimeline] = useState<PrivateTimelineEntry[]>([]);
  const [hasMore, setHasMore] = useState(false);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token || !dogId) return;
    let cancelled = false;
    ownersApi.passport(token, dogId).then((passport) => {
      if (cancelled) return;
      setDog(passport.dog);
      setTimeline(passport.timeline);
      setHasMore(passport.timeline_has_more);
    }).catch((err: unknown) => {
      if (!cancelled) setError(err instanceof ApiError ? err.message : "The pet timeline could not be loaded.");
    }).finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [dogId, token]);

  if (!token) return <Navigate to="/login" replace />;
  const ownerToken = token;
  if (loading) return <div className="registry-page"><LoadingStatus active title="Loading full timeline" detail="Preparing every saved Pet Dog record." /></div>;
  if (error) return <div className="registry-page"><p className="registry-alert" role="alert">{error}</p><Link className="registry-secondary-link" to={`/my-dogs/${dogId}`}>Back to pet profile</Link></div>;
  if (!dog) return <div className="registry-page"><p className="registry-empty">This Pet Dog profile could not be found.</p><Link className="registry-secondary-link" to="/my-dogs">Back to My Dogs</Link></div>;

  const visible = timeline.filter((item) => matchesFilter(item, filter));
  async function loadMore() {
    if (loadingMore) return;
    setLoadingMore(true);
    try {
      const page = await ownersApi.timeline(ownerToken, dogId, timeline.length);
      setTimeline((current) => [...current, ...page.entries]);
      setHasMore(page.has_more);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "More timeline entries could not be loaded.");
    } finally { setLoadingMore(false); }
  }

  return <div className="registry-page private-dog-timeline-page">
    <Link className="registry-back" to={`/my-dogs/${dog.id}`}>← Back to {dog.name}</Link>
    <header className="registry-heading"><div className="registry-heading-copy"><p className="eyebrow">Pet Dogs</p><h1>{dog.name} timeline</h1><p>Every saved photo observation, care event, mood entry, reminder, veterinary record, and assistant check in one private chronological history.</p></div></header>
    <section className="registry-tool-card private-dog-section" aria-labelledby="full-timeline-heading">
      <div className="private-dog-section-heading"><div><h2 id="full-timeline-heading">Full timeline</h2><p className="muted">Source, verification, and visibility remain visible on every entry.</p></div></div>
      <div className="registry-timeline-filters pet-timeline-filters" role="group" aria-label="Filter full pet timeline">
        {FILTERS.map(([key, label]) => <button key={key} type="button" className={filter === key ? "active" : undefined} aria-pressed={filter === key} onClick={() => setFilter(key)}>{label}</button>)}
      </div>
      {visible.length ? <div className="registry-timeline-list">{visible.map((item) => <TimelineEntry item={item} key={`${item.kind}-${item.id}-${item.occurred_at}`} />)}</div> : <p className="registry-empty">{timeline.length ? "No entries in this timeline filter yet." : "Your pet timeline is empty."}</p>}
      {hasMore && <button className="btn btn-secondary" type="button" onClick={() => void loadMore()} disabled={loadingMore}>{loadingMore ? "Loading more timeline…" : "Load more timeline entries"}</button>}
      {error && <p className="registry-alert" role="alert">{error}</p>}
    </section>
  </div>;
}
