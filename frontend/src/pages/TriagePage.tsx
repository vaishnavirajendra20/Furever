import { useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";

import { ClinicList } from "../components/ClinicList";
import { LoadingStatus } from "../components/LoadingStatus";
import { UrgencyBadge } from "../components/UrgencyBadge";
import { useAuth } from "../hooks/useAuth";
import { useTriage } from "../hooks/useTriage";
import { useVetLocator } from "../hooks/useVetLocator";
import type { AgeGroup, SeverityTrend } from "../lib/triageApi";

/** A processing indicator shown while an AI turn is in flight. */
function ProcessingPanel({ busy }: { busy: boolean }) {
  return <LoadingStatus active={busy} title="Preparing your care guidance" detail="Working with the information you provided." />;
}

/**
 * The triage conversation. UI_SPEC.md section 5.7: chat column, one question at a time,
 * tappable answer chips plus free text, sticky urgency indicator once determined, an
 * emergency banner the instant a red flag fires.
 *
 * It is available from a public registry passport's “Ask the care assistant” path. The
 * assistant receives structured visible observations only; it never receives the source
 * image and never diagnoses or prescribes.
 */
export function TriagePage() {
  const { dogId } = useParams();
  const query = new URLSearchParams(window.location.search);
  const privateDogId = query.get("privateDogId") ?? undefined;
  const lostCaseCode = query.get("lost") ?? undefined;
  const foundReportCode = query.get("found") ?? undefined;
  const emergency = query.get("emergency") === "1";
  return <DogTriageConversation key={dogId ?? privateDogId ?? lostCaseCode ?? foundReportCode ?? (emergency ? "emergency" : "anonymous")} registryDogId={dogId} privateDogId={privateDogId} lostCaseCode={lostCaseCode} foundReportCode={foundReportCode} emergency={emergency} />;
}

function DogTriageConversation({ registryDogId, privateDogId, lostCaseCode, foundReportCode, emergency }: { registryDogId?: string; privateDogId?: string; lostCaseCode?: string; foundReportCode?: string; emergency?: boolean }) {
  const { token } = useAuth();
  const ownerToken = privateDogId ? localStorage.getItem("furever-owner-token") : null;
  const { phase, state, error, busy, start, submitScreen, submitOpenText, submitAnswer, reset } =
    useTriage(ownerToken ?? token);

  if (phase === "setup") return <SetupStep onStart={(options) => start({ ...options, registryDogId, privateDogId, lostCaseCode, foundReportCode })} busy={busy} error={error} registryDogId={registryDogId} privateDogId={privateDogId} lostCaseCode={lostCaseCode} foundReportCode={foundReportCode} emergency={emergency} />;

  if (phase === "error") {
    return (
      <TriageFrame registryDogId={registryDogId}>
        <div className="flow-panel">
          <div className="flow-text" role="alert">
            <h1 className="flow-heading">Something went wrong</h1>
            <p className="muted">{error ?? "The conversation could not continue."}</p>
          </div>
          <div className="flow-actions">
            <button type="button" className="btn btn-primary" onClick={reset}>
              Start over
            </button>
          </div>
        </div>
      </TriageFrame>
    );
  }

  if (!state) return null;

  if (phase === "screen" && state.pending_question) {
    return (
      <TriageFrame registryDogId={registryDogId} error={error}>
        <ScreenStep
          prompt={state.pending_question.prompt}
          options={state.pending_question.options}
          busy={busy}
          onSubmit={(ids, note) => void submitScreen(ids, note)}
        />
      </TriageFrame>
    );
  }

  if (phase === "describe" && state.pending_question) {
    return (
      <TriageFrame registryDogId={registryDogId} error={error}>
        <DescribeStep
          prompt={state.pending_question.prompt}
          busy={busy}
          onSubmit={(text, episode) => void submitOpenText(text, episode)}
        />
      </TriageFrame>
    );
  }

  if (phase === "conversation" && state.pending_question) {
    return (
      <TriageFrame registryDogId={registryDogId} error={error}>
        <UrgencyBadge level={state.urgency} sticky />
        <ConversationStep
          key={state.pending_question.options[0]?.symptom_id ?? state.pending_question.prompt}
          prompt={state.pending_question.prompt}
          busy={busy}
          onAnswer={(present, freeText) =>
            void submitAnswer(state.pending_question!.options[0].symptom_id, present, freeText)
          }
        />
      </TriageFrame>
    );
  }

  if (phase === "complete" && state.result) {
    return (
      <TriageFrame registryDogId={registryDogId}>
        <ResultStep result={state.result} onRestart={reset} registryDogId={registryDogId} />
      </TriageFrame>
    );
  }

  return null;
}

function TriageFrame({ registryDogId, error, children }: { registryDogId?: string; error?: string | null; children: ReactNode }) {
  return (
    <div className={registryDogId ? "registry-page" : "page"}>
      {error && <p className="registry-alert" role="alert">{error}</p>}
      {children}
    </div>
  );
}

function SetupStep({
  onStart,
  busy,
  error,
  registryDogId,
  privateDogId,
  lostCaseCode,
  foundReportCode,
  emergency,
}: {
  onStart: (options: {
    ageGroup?: AgeGroup;
    isPregnantOrRecentlyWhelped?: boolean;
  }) => void;
  busy: boolean;
  error: string | null;
  registryDogId?: string;
  privateDogId?: string;
  lostCaseCode?: string;
  foundReportCode?: string;
  emergency?: boolean;
}) {
  const [ageGroup, setAgeGroup] = useState<AgeGroup>("unknown");
  const [pregnant, setPregnant] = useState(false);
  const backPath = registryDogId ? `/registry/dogs/${registryDogId}` : "/registry";

  return (
    <TriageFrame registryDogId={registryDogId} error={error}>
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">{emergency ? "Emergency care check" : "Care assistant"}</h1>
          <p className="muted">
            {emergency ? "Answer the urgent symptom questions first, then we will show nearby-vet guidance." : "A few questions about your dog's condition, so we can suggest how urgently they may need to see a vet."}
          </p>
          <p className="registry-chat-context">{emergency ? "Emergency pathway: if the dog is struggling to breathe, collapsing, bleeding heavily, or unresponsive, contact an emergency veterinarian immediately." : privateDogId ? "Pet profile context: only your selected dog and owner-authorized records are used." : lostCaseCode ? "Lost-alert context: markings and safe next steps only; no ownership decision is made." : foundReportCode ? "Found-report context: evidence organization and uncertainty only; no ownership decision is made." : registryDogId ? "This conversation will use the shared passport's visible observations as context. They are not diagnoses." : "Observation-only guidance: this assistant does not diagnose or prescribe."}</p>
        </div>

        <label className="field">
          <span className="field-label">Dog&apos;s age</span>
          <select
            className="field-input"
            disabled={busy}
            value={ageGroup}
            onChange={(e) => setAgeGroup(e.target.value as AgeGroup)}
          >
            <option value="unknown">Not sure</option>
            <option value="puppy">Puppy (under 1 year)</option>
            <option value="adult">Adult</option>
            <option value="senior">Senior</option>
          </select>
        </label>

        <label className="field-checkbox">
          <input
            type="checkbox"
            disabled={busy}
            checked={pregnant}
            onChange={(e) => setPregnant(e.target.checked)}
          />
          <span>Pregnant or recently whelped</span>
        </label>

        <ProcessingPanel busy={busy} />
        <div className="flow-actions">
          <button
            type="button"
            className="btn btn-primary"
            disabled={busy} aria-busy={busy}
            onClick={() =>
              onStart({
                ageGroup,
                isPregnantOrRecentlyWhelped: pregnant,
              })
            }
          >
            Start
          </button>
          <Link to={backPath} className="btn btn-secondary">
            {registryDogId ? "Back to care passport" : "Back to registry"}
          </Link>
        </div>
      </div>
    </TriageFrame>
  );
}

function ScreenStep({
  prompt,
  options,
  busy,
  onSubmit,
}: {
  prompt: string;
  options: { symptom_id: string; label: string; lay_description: string }[];
  busy: boolean;
  onSubmit: (presentSymptomIds: string[], note?: string) => void;
}) {
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [note, setNote] = useState("");

  const toggle = (symptomId: string) => {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(symptomId)) next.delete(symptomId);
      else next.add(symptomId);
      return next;
    });
  };

  return (
    <div className="card flow-panel">
      <div className="flow-text">
        <h1 className="flow-heading">{prompt}</h1>
        <p className="muted">Select anything that applies. This comes first, before anything else.</p>
      </div>

      <ul className="symptom-list">
        {options.map((option) => (
          <li key={option.symptom_id} className="symptom-item">
            <label>
              <input
                type="checkbox"
                disabled={busy}
                checked={selected.has(option.symptom_id)}
                onChange={() => toggle(option.symptom_id)}
              />
              <span className="symptom-label">{option.label}</span>
              <span className="symptom-description muted">{option.lay_description}</span>
            </label>
          </li>
        ))}
      </ul>

      <label className="field">
        <span className="field-label">
          Describe what's going on, in your own words (optional)
        </span>
        <textarea
          className="field-input field-textarea"
          disabled={busy}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          rows={3}
          placeholder="e.g. it started yesterday after she got into the trash..."
        />
        <span className="muted field-hint">
          We read this too - anything you describe here that matches a known symptom is
          taken into account exactly like ticking a box above, including anything urgent.
        </span>
      </label>

      <ProcessingPanel busy={busy} />
      <div className="flow-actions">
        <button
          type="button"
          className="btn btn-primary"
          disabled={busy} aria-busy={busy}
          onClick={() => onSubmit(Array.from(selected), note)}
        >
          Continue
        </button>
      </div>

      <p className="disclaimer">
        This is an AI-assisted support tool, not a substitute for a veterinarian.
      </p>
    </div>
  );
}

/**
 * Offered once, right after the emergency screen and before any specific yes/no question -
 * a real description here can answer several of the fixed questions at once (read by the
 * same free-text extraction as every other note), so the questions that follow only ever
 * cover what this didn't. Skippable: "Continue" works with nothing typed, same as the
 * fixed questions' "Not sure / skip" chip.
 */
function DescribeStep({
  prompt,
  busy,
  onSubmit,
}: {
  prompt: string;
  busy: boolean;
  onSubmit: (
    text?: string,
    episode?: { onset?: string; duration?: string; severity_trend?: SeverityTrend },
  ) => void;
}) {
  const [text, setText] = useState("");
  const [onset, setOnset] = useState("");
  const [duration, setDuration] = useState("");
  const [severityTrend, setSeverityTrend] = useState<SeverityTrend | "">("");

  const episode =
    onset || duration || severityTrend
      ? {
          onset: onset.trim() || undefined,
          duration: duration.trim() || undefined,
          severity_trend: (severityTrend || undefined) as SeverityTrend | undefined,
        }
      : undefined;

  return (
    <div className="card flow-panel">
      <div className="flow-text">
        <h1 className="flow-heading">{prompt}</h1>
      </div>

      <label className="field">
        <textarea
          className="field-input field-textarea"
          disabled={busy}
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={5}
          autoFocus
          placeholder="e.g. she's been throwing up since last night, barely ate this morning, and seems more tired than usual..."
        />
      </label>

      <label className="field">
        <span className="field-label">When did it start? (optional)</span>
        <input
          className="field-input"
          disabled={busy}
          value={onset}
          onChange={(e) => setOnset(e.target.value)}
          placeholder="e.g. this morning, or about 3 days ago"
        />
      </label>

      <label className="field">
        <span className="field-label">How long has it lasted? (optional)</span>
        <input
          className="field-input"
          disabled={busy}
          value={duration}
          onChange={(e) => setDuration(e.target.value)}
          placeholder="e.g. a few hours, or 2 days"
        />
      </label>

      <label className="field">
        <span className="field-label">Is it changing? (optional)</span>
        <select
          className="field-input"
          disabled={busy}
          value={severityTrend}
          onChange={(e) => setSeverityTrend(e.target.value as SeverityTrend | "")}
        >
          <option value="">Not sure</option>
          <option value="improving">Getting better</option>
          <option value="stable">About the same</option>
          <option value="worsening">Getting worse</option>
        </select>
      </label>

      <ProcessingPanel busy={busy} />
      <div className="flow-actions">
        <button
          type="button"
          className="btn btn-primary"
          disabled={busy} aria-busy={busy}
          onClick={() => onSubmit(text, episode)}
        >
          Continue
        </button>
      </div>

      <p className="disclaimer">
        This is an AI-assisted support tool, not a substitute for a veterinarian.
      </p>
    </div>
  );
}

function ConversationStep({
  prompt,
  busy,
  onAnswer,
}: {
  prompt: string;
  busy: boolean;
  onAnswer: (present: boolean | null, freeText?: string) => void;
}) {
  const [freeText, setFreeText] = useState("");

  return (
    <div className="card flow-panel">
      <div className="flow-text">
        <h1 className="flow-heading">{prompt}</h1>
      </div>

      <ProcessingPanel busy={busy} />
      <div className="chip-row" aria-busy={busy}>
        <button
          type="button"
          className="chip"
          disabled={busy}
          onClick={() => onAnswer(true, freeText)}
        >
          Yes
        </button>
        <button
          type="button"
          className="chip"
          disabled={busy}
          onClick={() => onAnswer(false, freeText)}
        >
          No
        </button>
        <button
          type="button"
          className="chip"
          disabled={busy}
          onClick={() => onAnswer(null, freeText)}
        >
          Not sure / skip
        </button>
      </div>

      <label className="field">
        <span className="field-label">
          Anything else to describe about this, in your own words? (optional)
        </span>
        <textarea
          className="field-input field-textarea"
          disabled={busy}
          value={freeText}
          onChange={(e) => setFreeText(e.target.value)}
          rows={2}
        />
        <span className="muted field-hint">
          We read this too, including anything that suggests another symptom.
        </span>
      </label>
    </div>
  );
}

function ResultStep({
  result,
  onRestart,
  registryDogId,
}: {
  result: {
    urgency: "emergency_now" | "urgent_24h" | "soon_routine" | "monitor_at_home";
    triggered_red_flags: string[];
    possible_explanations: { label: string; supporting_observations: string[] }[];
    recommended_next_steps: string[];
    what_to_monitor: string[];
    disclaimer: string;
    breed_context: string[];
  };
  onRestart: () => void;
  registryDogId?: string;
}) {
  const backPath = registryDogId ? `/registry/dogs/${registryDogId}` : "/registry";

  return (
    <div className="flow-panel">
      <UrgencyBadge level={result.urgency} />

      {result.triggered_red_flags.length > 0 && (
        <div className="card urgency-callout">
          <p>
            Based on what you reported, this may be an emergency. Please seek veterinary
            care right away rather than waiting for the rest of this guidance.
          </p>
        </div>
      )}

      <div className="card">
        <h2 className="feature-heading">Recommended next steps</h2>
        <ul className="next-list">
          {result.recommended_next_steps.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ul>
      </div>

      <VetFinder emergencyOnly={result.urgency === "emergency_now"} />

      {result.possible_explanations.length > 0 && (
        <div className="card">
          <h2 className="feature-heading">Possible explanations</h2>
          <p className="muted">
            These are possibilities to raise with a veterinarian, not a diagnosis.
          </p>
          <ul className="next-list">
            {result.possible_explanations.map((explanation) => (
              <li key={explanation.label}>
                <strong>Possible: {explanation.label}</strong>
                {explanation.supporting_observations.length > 0 && (
                  <ul className="sub-list">
                    {explanation.supporting_observations.map((observation) => (
                      <li key={observation}>{observation}</li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="card">
        <h2 className="feature-heading">What to watch for</h2>
        <ul className="next-list">
          {result.what_to_monitor.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>

      {result.breed_context.length > 0 && (
        <div className="card">
          <h2 className="feature-heading">Breed-linked context</h2>
          <ul className="next-list">
            {result.breed_context.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </div>
      )}

      <p className="disclaimer">{result.disclaimer}</p>

      <div className="flow-actions">
        <button type="button" className="btn btn-primary" onClick={onRestart}>
          Start a new conversation
        </button>
        <Link to={backPath} className="btn btn-secondary">
          {registryDogId ? "Back to care passport" : "Back to registry"}
        </Link>
      </div>
    </div>
  );
}

/**
 * PROJECT_ROADMAP.md Part 10, task 10: when urgency is EMERGENCY_NOW this must be
 * reachable "without requiring the user to navigate anywhere" - it's rendered directly in
 * the result screen (not a separate page) and styled more prominently in that case, but
 * geolocation is still only ever requested from a real click (§8's consent requirement) -
 * never fired automatically just because urgency is high.
 */
function VetFinder({ emergencyOnly }: { emergencyOnly: boolean }) {
  const { phase, clinics, searchedRadiusKm, attribution, error, locateMe, searchByAddress, reset } =
    useVetLocator();
  const [manualEntryOpen, setManualEntryOpen] = useState(false);
  const [manualQuery, setManualQuery] = useState("");

  const heading = emergencyOnly ? "Find emergency vets near you" : "Find a vet near you";

  if (phase === "idle") {
    return (
      <div className={emergencyOnly ? "card vet-finder vet-finder-emergency" : "card vet-finder"}>
        <h2 className="feature-heading">{heading}</h2>
        <p className="muted">
          We ask your browser for your location and send it to OpenStreetMap&apos;s free clinic
          lookup, rounded to about 100 m - never stored precisely, never shared for anything
          else.
        </p>
        <div className="flow-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => locateMe(emergencyOnly)}
          >
            Use my location
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => setManualEntryOpen(true)}
          >
            Enter an address instead
          </button>
        </div>
        {manualEntryOpen && (
          <div className="field vet-manual-entry">
            <input
              className="field-input"
              value={manualQuery}
              onChange={(e) => setManualQuery(e.target.value)}
              placeholder="Area, city, or address"
            />
            <button
              type="button"
              className="btn btn-primary"
              disabled={!manualQuery.trim()}
              onClick={() => void searchByAddress(manualQuery, emergencyOnly)}
            >
              Search
            </button>
          </div>
        )}
      </div>
    );
  }

  if (phase === "locating" || phase === "searching") {
    return (
      <div className="card vet-finder">
        <p className="muted">Looking for nearby vets…</p>
      </div>
    );
  }

  if (phase === "error") {
    return (
      <div className="card vet-finder">
        <p role="alert">{error}</p>
        <button type="button" className="btn btn-secondary" onClick={reset}>
          Try again
        </button>
      </div>
    );
  }

  return (
    <div className="card vet-finder">
      <h2 className="feature-heading">{heading}</h2>
      <ClinicList clinics={clinics} searchedRadiusKm={searchedRadiusKm ?? 0} />
      {attribution && <p className="muted vet-attribution">{attribution}</p>}
      <button type="button" className="btn btn-secondary" onClick={reset}>
        Search again
      </button>
    </div>
  );
}
