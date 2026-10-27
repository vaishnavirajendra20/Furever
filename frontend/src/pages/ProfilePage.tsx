import { useState, type FormEvent } from "react";

import { MoodPanel } from "../components/MoodPanel";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../lib/api";

function ageLabel(dateOfBirth: string | null): string | null {
  if (!dateOfBirth) return null;
  const dob = new Date(dateOfBirth);
  if (Number.isNaN(dob.getTime())) return null;
  const years = Math.floor((Date.now() - dob.getTime()) / (365.25 * 24 * 3600 * 1000));
  if (years < 0) return null;
  if (years < 1) return "under 1 year";
  return `${years} ${years === 1 ? "year" : "years"} old`;
}

/**
 * The Dog Profile - the authenticated landing screen and the central hub.
 *
 * Shows the dog's saved profile in glass panels, offers an obvious Edit action, and hosts
 * the daily mood tracker (Current Mood + timeline). Breed is entered and edited manually;
 * there is no automated breed identification anywhere in the product.
 */
export function ProfilePage() {
  const { dog, token, updateProfile } = useAuth();
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const [name, setName] = useState("");
  const [breed, setBreed] = useState("");
  const [sex, setSex] = useState("");
  const [weightKg, setWeightKg] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [allergies, setAllergies] = useState("");
  const [conditions, setConditions] = useState("");

  if (!dog) return null;

  const beginEdit = () => {
    setName(dog.name);
    setBreed(dog.breed ?? "");
    setSex(dog.sex ?? "");
    setWeightKg(dog.weight_kg === null ? "" : String(dog.weight_kg));
    setDateOfBirth(dog.date_of_birth ?? "");
    setAllergies(dog.allergies ?? "");
    setConditions(dog.medical_conditions ?? "");
    setError(null);
    setSaved(false);
    setEditing(true);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      await updateProfile({
        name: name.trim(),
        breed: breed.trim() || null,
        sex: sex || null,
        weight_kg: weightKg === "" ? null : Number(weightKg),
        date_of_birth: dateOfBirth || null,
        allergies: allergies.trim() || null,
        medical_conditions: conditions.trim() || null,
      });
      setEditing(false);
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      {editing ? (
        <div className="card">
          <form onSubmit={(event) => void submit(event)} className="auth-form">
            <div className="flow-text">
              <h1 className="flow-heading">Edit {dog.name}&apos;s profile</h1>
            </div>

            <label className="field">
              <span className="field-label">Dog&apos;s name</span>
              <input className="field-input" value={name} onChange={(e) => setName(e.target.value)} required />
            </label>

            <div className="auth-row">
              <label className="field">
                <span className="field-label">Breed</span>
                <input className="field-input" value={breed} onChange={(e) => setBreed(e.target.value)} />
              </label>
              <label className="field">
                <span className="field-label">Sex</span>
                <select className="field-input" value={sex} onChange={(e) => setSex(e.target.value)}>
                  <option value="">Not specified</option>
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                </select>
              </label>
            </div>

            <div className="auth-row">
              <label className="field">
                <span className="field-label">Weight (kg)</span>
                <input
                  className="field-input"
                  type="number"
                  step="0.1"
                  min="0"
                  value={weightKg}
                  onChange={(e) => setWeightKg(e.target.value)}
                />
              </label>
              <label className="field">
                <span className="field-label">Date of birth</span>
                <input
                  className="field-input"
                  type="date"
                  value={dateOfBirth}
                  onChange={(e) => setDateOfBirth(e.target.value)}
                />
              </label>
            </div>

            <label className="field">
              <span className="field-label">Allergies</span>
              <input className="field-input" value={allergies} onChange={(e) => setAllergies(e.target.value)} />
            </label>

            <label className="field">
              <span className="field-label">Medical conditions</span>
              <textarea
                className="field-input field-textarea"
                rows={2}
                value={conditions}
                onChange={(e) => setConditions(e.target.value)}
              />
            </label>

            {error && (
              <p className="auth-error" role="alert">
                {error}
              </p>
            )}

            <div className="flow-actions">
              <button type="submit" className="btn btn-primary" disabled={busy}>
                Save changes
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={busy}
                onClick={() => setEditing(false)}
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      ) : (
        <>
          {saved && (
            <p className="auth-saved" role="status">
              Profile updated.
            </p>
          )}

          <section className="card profile-hero">
            <div className="profile-hero-main">
              <span className="profile-hero-avatar" aria-hidden="true">
                {dog.name.charAt(0).toUpperCase()}
              </span>
              <div>
                <h1 className="profile-hero-name">{dog.name}</h1>
                <p className="muted">
                  {dog.breed || "Breed not recorded"}
                  {ageLabel(dog.date_of_birth) ? ` · ${ageLabel(dog.date_of_birth)}` : ""}
                </p>
              </div>
            </div>
            <button type="button" className="btn btn-primary" onClick={beginEdit}>
              Edit profile
            </button>
          </section>

          <div className="profile-grid">
            <ProfileField label="Breed" value={dog.breed} />
            <ProfileField label="Sex" value={dog.sex === "female" ? "Female" : dog.sex === "male" ? "Male" : dog.sex} />
            <ProfileField label="Weight" value={dog.weight_kg === null ? null : `${dog.weight_kg} kg`} />
            <ProfileField label="Date of birth" value={dog.date_of_birth} />
            <ProfileField label="Allergies" value={dog.allergies} wide />
            <ProfileField label="Medical conditions" value={dog.medical_conditions} wide />
          </div>

          <div className="card">
            <MoodPanel token={token ?? ""} />
          </div>
        </>
      )}
    </div>
  );
}

function ProfileField({ label, value, wide }: { label: string; value: string | null; wide?: boolean }) {
  return (
    <div className={`card profile-card${wide ? " profile-card-wide" : ""}`}>
      <span className="profile-card-label">{label}</span>
      <span className="profile-card-value">{value && value.length > 0 ? value : "Not recorded"}</span>
    </div>
  );
}
