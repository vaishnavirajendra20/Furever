import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import { StarBorder } from "../components/StarBorder";
import { useAuth } from "../hooks/useAuth";
import { useTheme } from "../hooks/useTheme";
import { ApiError } from "../lib/api";

/**
 * Sign-in and dog-profile creation. Task 2.1 requirements 2-3: a login id + password
 * workflow, and after logging in the dog's profile is loaded and the main interface
 * opens on the Dog Profile.
 *
 * There is no existing account system to reuse (PROJECT_INVENTORY.md section 6), so this
 * page also creates the first dog account. The primary action is a StarBorder button,
 * coloured to stay visible against the current theme's background.
 */
export function LoginPage() {
  const { status, login, register } = useAuth();
  const { theme } = useTheme();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Shared fields.
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  // Register-only fields.
  const [name, setName] = useState("");
  const [breed, setBreed] = useState("");
  const [sex, setSex] = useState("");
  const [weightKg, setWeightKg] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [allergies, setAllergies] = useState("");
  const [conditions, setConditions] = useState("");

  // Already signed in? Nothing to do here. (After all hooks, to keep hook order stable.)
  if (status === "authenticated") return <Navigate to="/profile" replace />;

  const switchMode = (next: "login" | "register") => {
    setMode(next);
    setError(null);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") {
        await login(loginId.trim(), password);
      } else {
        await register({
          login_id: loginId.trim(),
          password,
          name: name.trim(),
          breed: breed.trim() || undefined,
          sex: sex || undefined,
          weight_kg: weightKg === "" ? undefined : Number(weightKg),
          date_of_birth: dateOfBirth || undefined,
          allergies: allergies.trim() || undefined,
          medical_conditions: conditions.trim() || undefined,
        });
      }
      navigate("/profile");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const isRegister = mode === "register";
  const starColor = theme === "dark" ? "#ffffff" : "#5a3a1a";

  return (
    <div className="auth-screen">
      <div className="card auth-card">
        <div className="flow-text">
          <h1 className="flow-heading">{isRegister ? "Create a dog profile" : "Sign in"}</h1>
          <p className="muted">
            {isRegister
              ? "Your dog gets its own login so its history, medication and assessments stay together."
              : "Sign in to open your dog's profile and continue."}
          </p>
        </div>

        <form onSubmit={(event) => void submit(event)} className="auth-form">
          <label className="field">
            <span className="field-label">Login ID</span>
            <input
              className="field-input"
              value={loginId}
              onChange={(e) => setLoginId(e.target.value)}
              autoComplete="username"
              minLength={3}
              required
            />
          </label>

          <label className="field">
            <span className="field-label">Password</span>
            <input
              className="field-input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={isRegister ? "new-password" : "current-password"}
              minLength={8}
              required
            />
          </label>

          {isRegister && (
            <>
              <label className="field">
                <span className="field-label">Dog&apos;s name</span>
                <input
                  className="field-input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </label>

              <div className="auth-row">
                <label className="field">
                  <span className="field-label">Breed</span>
                  <input
                    className="field-input"
                    value={breed}
                    onChange={(e) => setBreed(e.target.value)}
                    placeholder="e.g. Labrador Retriever"
                  />
                </label>
                <label className="field">
                  <span className="field-label">Sex</span>
                  <select
                    className="field-input"
                    value={sex}
                    onChange={(e) => setSex(e.target.value)}
                  >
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
                <input
                  className="field-input"
                  value={allergies}
                  onChange={(e) => setAllergies(e.target.value)}
                />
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
            </>
          )}

          {error && (
            <p className="auth-error" role="alert">
              {error}
            </p>
          )}

          <div className="flow-actions">
            <StarBorder type="submit" color={starColor} disabled={busy}>
              {isRegister ? "Create profile" : "Sign in"}
            </StarBorder>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={busy}
              onClick={() => switchMode(isRegister ? "login" : "register")}
            >
              {isRegister ? "I already have an account" : "Create a new profile"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
