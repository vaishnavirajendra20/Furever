import { useState } from "react";

import { PhotoCapture } from "../components/PhotoCapture";
import { LoadingStatus } from "../components/LoadingStatus";
import { ApiError, request } from "../lib/api";
import { prepareForUpload } from "../lib/downscale";

type FoundResult = { public_code: string; match: { state: string; message: string; automatic_matching_is_advisory: boolean }; photo_url: string };

export function FoundReportPage() {
  const [file, setFile] = useState<File | null>(null);
  const [area, setArea] = useState("");
  const [notes, setNotes] = useState("");
  const [result, setResult] = useState<FoundResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    if (!file) { setError("Choose a clear photo of the found dog first."); return; }
    setBusy(true);
    try {
      const prepared = await prepareForUpload(file);
      const body = new FormData();
      body.append("file", prepared.blob, prepared.filename);
      body.append("location_label", area);
      body.append("notes", notes);
      body.append("contact_preference", "platform_relay");
      setResult(await request<FoundResult>("/found-reports", { method: "POST", body }));
      setError("");
    } catch (err) { setError(err instanceof ApiError ? err.message : "The found report could not be saved."); }
    finally { setBusy(false); }
  };
  return <div className="registry-tool-page"><section className="registry-tool-hero"><div><p className="eyebrow">Found dog report</p><h1>Help reunite a dog safely</h1><p>Share a photo and general area. Matching is advisory and never reveals private owner contact details.</p></div></section><section className="registry-tool-card"><form className="found-report-form" onSubmit={(event) => { event.preventDefault(); void submit(); }}><div className="found-report-photo"><PhotoCapture id="found-dog-photo" file={file} onChange={setFile} alt="Found dog" help="Use one clear dog photo. Avoid exact addresses or private information." /></div><label className="found-report-field"><span className="field-label">General area</span><input className="field-input" value={area} onChange={(event) => setArea(event.target.value)} placeholder="General area, not an exact address" required /></label><label className="found-report-field"><span className="field-label">Notes <span className="muted">(optional)</span></span><textarea className="field-input" value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Visible markings or safe approach notes" /></label><LoadingStatus active={busy} title="Saving your found report" detail="Cleaning the photo and checking for advisory lost-dog matches." /><button className="registry-primary-button" type="submit" disabled={busy}>{busy ? "Saving report…" : "Submit found report"}</button></form>{error && <p className="registry-alert" role="alert">{error}</p>}</section>{result && <section className="registry-match-result" aria-live="polite"><p className="eyebrow">Report saved</p><h2>{result.match.state === "possible_match" ? "Possible lost-dog match" : result.match.state === "needs_confirmation" ? "Needs human confirmation" : "No safe match yet"}</h2><p>{result.match.message}</p><p>Reference: {result.public_code}</p></section>}</div>;
}
