import { useEffect, useMemo, useState } from "react";

import { ApiError } from "../lib/api";
import { localDateString, MOOD_OPTIONS, moodLabel, moodsApi, type MoodEntry, type MoodKey } from "../lib/moodsApi";

/** Number of days shown on the mood timeline's horizontal axis. */
const CHART_DAYS = 30;

/** A stable categorical ordering, top to bottom. Not a numeric score - just a layout. */
const Y_ORDER: MoodKey[] = ["happy", "calm", "normal", "anxious", "low_energy", "uncomfortable"];

function parseLocalDate(iso: string): Date {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day);
}

/**
 * Daily mood tracking, rendered inside the Dog Profile.
 *
 * Records one canonical entry per calendar day (the backend upserts on dog + date). The
 * timeline is a categorical chart - mood names on the vertical axis, dates on the
 * horizontal - deliberately not a numeric "mood score".
 */
export function MoodPanel({ token }: { token: string }) {
  const [entries, setEntries] = useState<MoodEntry[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<MoodKey | null>(null);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const today = localDateString();

  const load = () => {
    setLoading(true);
    setError(null);
    moodsApi
      .list(token)
      .then((list) => {
        setEntries(list);
        // Pre-fill the editor from today's entry so "save" reads as an update.
        const todayEntry = list.find((entry) => entry.entry_date === today);
        setSelected(todayEntry ? (todayEntry.mood as MoodKey) : null);
        setNote(todayEntry?.note ?? "");
      })
      .catch((err: Error) => setError(err instanceof ApiError ? err.message : "Could not load mood history."))
      .finally(() => setLoading(false));
  };

  useEffect(load, [token, today]);

  const save = async () => {
    if (selected === null) return;
    setSaving(true);
    setSaveError(null);
    setSaved(false);
    try {
      const savedEntry = await moodsApi.save(token, selected, note.trim() || null, today);
      setEntries((current) => {
        const rest = (current ?? []).filter((entry) => entry.entry_date !== savedEntry.entry_date);
        return [savedEntry, ...rest].sort((a, b) => (a.entry_date < b.entry_date ? 1 : -1));
      });
      setSaved(true);
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : "Could not save today's mood.");
    } finally {
      setSaving(false);
    }
  };

  const chartEntries = useMemo(() => {
    if (!entries) return [];
    const windowStart = parseLocalDate(localDateString(new Date(Date.now() - (CHART_DAYS - 1) * 86400000)));
    return entries
      .filter((entry) => parseLocalDate(entry.entry_date) >= windowStart)
      .sort((a, b) => (a.entry_date < b.entry_date ? -1 : 1));
  }, [entries]);

  const olderCount = entries ? entries.length - chartEntries.length : 0;

  return (
    <section className="mood-panel" aria-labelledby="mood-heading">
      <div className="mood-header">
        <h2 id="mood-heading" className="mood-title">
          Current Mood
        </h2>
        <p className="muted">How your dog seems today. An observation, not a diagnosis.</p>
      </div>

      {/* Editor */}
      <div className="mood-editor">
        <div className="mood-options" role="radiogroup" aria-label="Choose today's mood">
          {MOOD_OPTIONS.map((option) => (
            <button
              key={option.key}
              type="button"
              role="radio"
              aria-checked={selected === option.key}
              className={`mood-chip${selected === option.key ? " mood-chip-selected" : ""}`}
              onClick={() => {
                setSelected(option.key);
                setSaved(false);
              }}
            >
              {option.label}
            </button>
          ))}
        </div>

        <label className="field">
          <span className="field-label">Note (optional)</span>
          <input
            className="field-input"
            value={note}
            onChange={(e) => {
              setNote(e.target.value);
              setSaved(false);
            }}
            maxLength={500}
            placeholder="e.g. played normally today"
          />
        </label>

        {saveError && (
          <p className="auth-error" role="alert">
            {saveError}
          </p>
        )}
        {saved && (
          <p className="mood-saved" role="status">
            Saved for today.
          </p>
        )}

        <div className="mood-actions">
          <button
            type="button"
            className="btn btn-primary"
            disabled={selected === null || saving}
            onClick={() => void save()}
          >
            {saving ? "Saving…" : "Save today's mood"}
          </button>
        </div>
      </div>

      {/* Timeline */}
      <div className="mood-timeline">
        <h3 className="mood-subtitle">Mood history</h3>

        {loading && <p className="muted">Loading mood history…</p>}

        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        {!loading && !error && chartEntries.length === 0 && (
          <p className="mood-empty">
            No moods recorded yet. Save today's mood and it will appear here.
          </p>
        )}

        {!loading && !error && chartEntries.length > 0 && (
          <>
            <MoodChart entries={chartEntries} />
            {olderCount > 0 && (
              <p className="muted mood-range-note">
                Showing the last {CHART_DAYS} days · {olderCount} older {olderCount === 1 ? "entry" : "entries"} not shown.
              </p>
            )}
            <ul className="mood-history-list" aria-label="Mood history">
              {chartEntries.map((entry) => (
                <li key={entry.id} className="mood-history-row">
                  <span className="mood-history-date">{formatDate(entry.entry_date)}</span>
                  <span className="mood-history-value">{moodLabel(entry.mood as MoodKey)}</span>
                  {entry.note && <span className="mood-history-note muted">{entry.note}</span>}
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </section>
  );
}

function formatDate(iso: string): string {
  const date = parseLocalDate(iso);
  const today = parseLocalDate(localDateString());
  const yesterday = parseLocalDate(localDateString(new Date(Date.now() - 86400000)));
  if (date.getTime() === today.getTime()) return "Today";
  if (date.getTime() === yesterday.getTime()) return "Yesterday";
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

/**
 * A categorical timeline: six named mood bands on the vertical axis, dates on the
 * horizontal. Points sit on a band, not on a numeric scale - the vertical position only
 * says *which* mood was recorded, so nothing here reads as a "mood score".
 */
function MoodChart({ entries }: { entries: MoodEntry[] }) {
  const width = 640;
  const height = 260;
  const padL = 132;
  const padR = 16;
  const padT = 16;
  const padB = 32;

  const windowEnd = parseLocalDate(localDateString());
  const windowStart = parseLocalDate(localDateString(new Date(Date.now() - (CHART_DAYS - 1) * 86400000)));
  const spanMs = windowEnd.getTime() - windowStart.getTime();

  const plotW = width - padL - padR;
  const plotH = height - padT - padB;
  const bandH = plotH / Y_ORDER.length;

  const xFor = (entry: MoodEntry) =>
    padL + ((parseLocalDate(entry.entry_date).getTime() - windowStart.getTime()) / spanMs) * plotW;
  const yFor = (mood: MoodKey) =>
    padT + (Y_ORDER.indexOf(mood) + 0.5) * bandH;

  const points = entries.map((entry) => ({
    x: xFor(entry),
    y: yFor(entry.mood as MoodKey),
    entry,
  }));

  const linePath = points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  // A few date ticks across the window.
  const ticks = [0, 7, 14, 21, 29].map((daysAgo) => {
    const d = new Date(windowEnd.getTime() - daysAgo * 86400000);
    return {
      x: padL + ((29 - daysAgo) / 29) * plotW,
      label: d.toLocaleDateString(undefined, { month: "short", day: "numeric" }),
    };
  });

  return (
    <figure className="mood-chart" role="img" aria-label="Mood timeline chart, categorical">
      <svg viewBox={`0 0 ${width} ${height}`} className="mood-chart-svg" aria-hidden="true">
        {/* Horizontal grid lines at each band. */}
        {Y_ORDER.map((mood, i) => {
          const y = padT + i * bandH;
          return (
            <line key={mood} x1={padL} x2={width - padR} y1={y} y2={y} className="mood-grid" />
          );
        })}

        {/* Band labels. */}
        {Y_ORDER.map((mood, i) => (
          <text
            key={mood}
            x={padL - 10}
            y={padT + (i + 0.5) * bandH}
            className="mood-axis-label"
            textAnchor="end"
            dominantBaseline="middle"
          >
            {moodLabel(mood)}
          </text>
        ))}

        {/* Date ticks. */}
        {ticks.map((tick) => (
          <g key={tick.label}>
            <line x1={tick.x} x2={tick.x} y1={padT} y2={height - padB} className="mood-grid" />
            <text x={tick.x} y={height - padB + 16} className="mood-axis-tick" textAnchor="middle">
              {tick.label}
            </text>
          </g>
        ))}

        {points.length > 1 && <path d={linePath} className="mood-line" fill="none" />}

        {points.map((p) => (
          <circle key={p.entry.id} cx={p.x} cy={p.y} r={5} className="mood-dot">
            <title>{`${formatDate(p.entry.entry_date)} — ${moodLabel(p.entry.mood as MoodKey)}${p.entry.note ? `: ${p.entry.note}` : ""}`}</title>
          </circle>
        ))}
      </svg>
    </figure>
  );
}
