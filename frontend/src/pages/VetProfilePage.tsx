import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";
import {
  veterinariansApi,
  type VetProfile,
  type VetReviewInput,
} from "../lib/veterinariansApi";

function RatingStars({ value }: { value: number | null }) {
  if (value === null) return <span className="muted">not rated</span>;
  return (
    <span className="rating-stars" aria-label={`${value} out of 5`}>
      {"★".repeat(value)}
      <span className="rating-empty">{"★".repeat(5 - value)}</span>
    </span>
  );
}

function formatPercent(value: number | null): string {
  return value === null ? "—" : `${value}%`;
}

function formatDate(iso: string | null): string {
  if (!iso) return "Unknown date";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "Unknown date" : date.toLocaleDateString();
}

const RATING_DIMENSIONS: { key: keyof VetReviewInput; label: string }[] = [
  { key: "overall_rating", label: "Overall experience" },
  { key: "communication_rating", label: "Communication and explanation" },
  { key: "professionalism_rating", label: "Professionalism and care" },
  { key: "clarity_rating", label: "Clarity of instructions" },
  { key: "accessibility_rating", label: "Accessibility and follow-up" },
  { key: "improvement_rating", label: "Improvement after treatment" },
];

/**
 * One veterinarian's profile: identity, a cautious owner-reported summary, and reviews
 * (Task 3.5). The summary always shows its sample sizes and never claims scientific
 * effectiveness; a small sample is presented as insufficient data, not a ranking.
 */
export function VetProfilePage() {
  const { vetId } = useParams<{ vetId: string }>();
  const { token } = useAuth();
  const [profile, setProfile] = useState<VetProfile | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [ratings, setRatings] = useState<Record<string, string>>({});
  const [writtenReview, setWrittenReview] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const load = async () => {
    if (!token || !vetId) return;
    try {
      setProfile(await veterinariansApi.get(token, vetId));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That veterinarian could not be loaded.");
    }
  };

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, vetId]);

  const hasRatingInput =
    Object.values(ratings).some((v) => v !== "") || writtenReview.trim() !== "";

  const submitReview = async () => {
    if (!token || !vetId || !hasRatingInput) return;
    setSubmitting(true);
    setFormError(null);
    const input: VetReviewInput = {
      written_review: writtenReview.trim() || null,
    };
    for (const { key } of RATING_DIMENSIONS) {
      const value = ratings[key];
      (input as Record<string, number | null>)[key] = value === "" ? null : Number(value);
    }
    try {
      await veterinariansApi.createReview(token, vetId, input);
      setRatings({});
      setWrittenReview("");
      await load();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "That review could not be saved.");
    } finally {
      setSubmitting(false);
    }
  };

  if (error) {
    return (
      <div className="page">
        <div className="card flow-panel">
          <div className="flow-text">
            <h1 className="flow-heading">Veterinarian unavailable</h1>
            <p className="muted">{error}</p>
          </div>
          <div className="flow-actions">
            <Link to="/history" className="btn btn-secondary">
              Back to History
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!profile) return null;
  const summary = profile.summary;

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">{profile.full_name}</h1>
          <p className="muted">
            {profile.clinic_name ?? "Clinic not recorded"}
            {profile.clinic_address ? ` · ${profile.clinic_address}` : ""}
          </p>
        </div>

        <div className="flow-actions">
          <Link to="/history" className="btn btn-secondary">
            Back to History
          </Link>
        </div>

        <div className="profile-grid">
          <div className="profile-field">
            <span className="field-label">Phone</span>
            <span className="profile-value">{profile.phone ?? "Not recorded"}</span>
          </div>
          <div className="profile-field">
            <span className="field-label">Email</span>
            <span className="profile-value">{profile.email ?? "Not recorded"}</span>
          </div>
          <div className="profile-field">
            <span className="field-label">Registration ID</span>
            <span className="profile-value">{profile.registration_id ?? "Not recorded"}</span>
          </div>
          <div className="profile-field">
            <span className="field-label">Identity / clinic verification</span>
            <span className="profile-value">
              {profile.identity_verification_status === "verified" ? "verified" : "unverified"} /{" "}
              {profile.clinic_verification_status === "verified" ? "verified" : "unverified"}
            </span>
          </div>
        </div>

        <h2 className="feature-heading">Owner-reported outcomes</h2>
        <p className="muted">
          {summary.recorded_visit_count} recorded visit
          {summary.recorded_visit_count === 1 ? "" : "s"} · {summary.outcome_report_count}{" "}
          outcome report{summary.outcome_report_count === 1 ? "" : "s"} · {summary.review_count}{" "}
          review{summary.review_count === 1 ? "" : "s"}
          {summary.period_from && summary.period_to
            ? ` · covering ${formatDate(summary.period_from)} to ${formatDate(summary.period_to)}`
            : ""}
        </p>

        {summary.outcome_report_count < 2 ? (
          <p className="muted">Not enough outcome reports yet to summarize.</p>
        ) : (
          <div className="profile-grid">
            <div className="profile-field">
              <span className="field-label">Reporting improvement</span>
              <span className="profile-value">{formatPercent(summary.improvement_percent)}</span>
            </div>
            <div className="profile-field">
              <span className="field-label">Reporting no improvement or worsening</span>
              <span className="profile-value">
                {formatPercent(summary.no_improvement_percent)}
              </span>
            </div>
            {summary.average_overall_rating !== null && (
              <div className="profile-field">
                <span className="field-label">Average overall rating</span>
                <span className="profile-value">
                  {summary.average_overall_rating.toFixed(1)} / 5
                </span>
              </div>
            )}
          </div>
        )}
        <p className="disclaimer">
          Owner-reported only — not a scientific measure of treatment effectiveness. Outcomes
          depend on diagnosis, severity, adherence and other factors.
        </p>

        <h2 className="feature-heading">Reviews</h2>
        {summary.recent_reviews.length === 0 ? (
          <p className="muted">No reviews yet.</p>
        ) : (
          <ul className="document-list">
            {summary.recent_reviews.map((review) => (
              <li key={review.id} className="review-item">
                <div className="review-ratings">
                  {review.overall_rating !== null && (
                    <span>
                      Overall <RatingStars value={review.overall_rating} />
                    </span>
                  )}
                  {review.from_recorded_visit && (
                    <span className="badge-ai">from a recorded visit</span>
                  )}
                </div>
                {review.written_review && <p className="review-text">{review.written_review}</p>}
              </li>
            ))}
          </ul>
        )}

        <h2 className="feature-heading">Rate this veterinarian</h2>
        <div className="visit-form">
          {RATING_DIMENSIONS.map(({ key, label }) => (
            <label key={key} className="field">
              <span className="field-label">{label}</span>
              <select
                className="field-input"
                value={ratings[key] ?? ""}
                onChange={(event) =>
                  setRatings((prev) => ({ ...prev, [key]: event.target.value }))
                }
              >
                <option value="">Not rated</option>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={String(n)}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
          ))}

          <label className="field">
            <span className="field-label">Written review (optional)</span>
            <textarea
              className="field-input"
              rows={3}
              value={writtenReview}
              onChange={(event) => setWrittenReview(event.target.value)}
              placeholder="Share your experience in your own words."
            />
          </label>

          <div className="flow-actions">
            <button
              type="button"
              className="btn btn-primary"
              disabled={!hasRatingInput || submitting}
              onClick={() => void submitReview()}
            >
              {submitting ? "Saving…" : "Submit review"}
            </button>
          </div>
          {formError && (
            <p className="auth-error" role="alert">
              {formError}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
