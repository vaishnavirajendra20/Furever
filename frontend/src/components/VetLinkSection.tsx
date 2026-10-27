import { useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";
import { visitsApi } from "../lib/visitsApi";
import { veterinariansApi, type Veterinarian } from "../lib/veterinariansApi";

/**
 * Links a visit to a normalized veterinarian profile (Task 3.5 section B). When a profile is
 * already linked it shows a link to it; otherwise the owner searches existing veterinarians
 * (registration id first, then name) or creates a new one, and the visit is linked to their
 * choice - never auto-merged on a name match alone.
 */
export function VetLinkSection({
  visitId,
  vetName,
  vetRegistrationId,
  veterinarianId,
  onLinked,
}: {
  visitId: string;
  vetName: string | null;
  vetRegistrationId: string | null;
  veterinarianId: string | null;
  onLinked: () => void;
}) {
  const { token } = useAuth();
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState<Veterinarian[] | null>(null);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [newClinic, setNewClinic] = useState("");
  const [newRegistrationId, setNewRegistrationId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (veterinarianId) {
    return (
      <div className="flow-actions">
        <Link to={`/veterinarians/${veterinarianId}`} className="btn btn-secondary">
          View {vetName ?? "veterinarian"} profile
        </Link>
      </div>
    );
  }

  const search = async () => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const name = query.trim() || vetName || undefined;
      const found = await veterinariansApi.match(token, {
        name,
        registration_id: vetRegistrationId ?? undefined,
      });
      setMatches(found);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not search for veterinarians.");
    } finally {
      setBusy(false);
    }
  };

  const link = async (vetId: string) => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      await visitsApi.linkVeterinarian(token, visitId, vetId);
      onLinked();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That veterinarian could not be linked.");
    } finally {
      setBusy(false);
    }
  };

  const createAndLink = async () => {
    if (!token || !newName.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const vet = await veterinariansApi.create(token, {
        full_name: newName.trim(),
        clinic_name: newClinic.trim() || null,
        registration_id: newRegistrationId.trim() || null,
      });
      await visitsApi.linkVeterinarian(token, visitId, vet.id);
      onLinked();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That veterinarian could not be created.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="visit-form">
      <p className="muted">This visit is not linked to a veterinarian profile.</p>

      <div className="flow-actions">
        <input
          className="field-input"
          placeholder={vetName ? `Search (e.g. ${vetName})` : "Search by name"}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void search()}>
          Search
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => setCreating((v) => !v)}>
          {creating ? "Cancel" : "Create new"}
        </button>
      </div>

      {matches !== null && matches.length > 0 && (
        <ul className="document-list">
          {matches.map((vet) => (
            <li key={vet.id} className="document-item">
              <span className="document-name">
                {vet.full_name}
                {vet.clinic_name ? ` · ${vet.clinic_name}` : ""}
              </span>
              <button type="button" className="btn btn-primary" onClick={() => void link(vet.id)}>
                Link
              </button>
            </li>
          ))}
        </ul>
      )}
      {matches !== null && matches.length === 0 && (
        <p className="muted">No matching veterinarian found.</p>
      )}

      {creating && (
        <div className="visit-form">
          <label className="field">
            <span className="field-label">Full name</span>
            <input className="field-input" value={newName} onChange={(e) => setNewName(e.target.value)} />
          </label>
          <label className="field">
            <span className="field-label">Clinic (optional)</span>
            <input className="field-input" value={newClinic} onChange={(e) => setNewClinic(e.target.value)} />
          </label>
          <label className="field">
            <span className="field-label">Registration ID (optional)</span>
            <input
              className="field-input"
              value={newRegistrationId}
              onChange={(e) => setNewRegistrationId(e.target.value)}
            />
          </label>
          <div className="flow-actions">
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy || !newName.trim()}
              onClick={() => void createAndLink()}
            >
              Create and link
            </button>
          </div>
        </div>
      )}

      {error && (
        <p className="auth-error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
