import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { ApiError, request } from "../lib/api";
import { prepareForUpload } from "../lib/downscale";

type MatchResult = {
  state: "candidates" | "needs_confirmation" | "new_or_uncertain";
  message: string;
  threshold: number;
  dog_confidence: number;
  candidates: {
    dog_id: string;
    public_code: string;
    display_name: string | null;
    score: number;
    reference_photo_id: string;
  }[];
};

export function RegistryMatchPage() {
  const [file, setFile] = useState<File>();
  const [result, setResult] = useState<MatchResult>();
  const [message, setMessage] = useState("");
  const [searching, setSearching] = useState(false);
  const [preview, setPreview] = useState("");
  const previewUrl = useRef("");
  const resultRef = useRef<HTMLElement>(null);
  const inFlight = useRef(false);

  useEffect(() => () => {
    if (previewUrl.current) URL.revokeObjectURL(previewUrl.current);
  }, []);

  useEffect(() => {
    if (result) resultRef.current?.focus();
  }, [result]);

  const search = async () => {
    if (inFlight.current) return;
    if (!file) {
      setMessage("Choose a clear photo of one dog first.");
      return;
    }
    inFlight.current = true;
    setSearching(true);
    setMessage("");
    setResult(undefined);
    try {
      const prepared = await prepareForUpload(file);
      const body = new FormData();
      body.append("file", prepared.blob, prepared.filename);
      setResult(await request<MatchResult>("/registry/match", { method: "POST", body }));
    } catch (error: unknown) {
      setMessage(error instanceof ApiError ? error.message : "The photo could not be searched.");
    } finally {
      inFlight.current = false;
      setSearching(false);
    }
  };

  return (
    <div className="registry-tool-page">
      <section className="registry-tool-hero">
        <div>
          <p className="eyebrow">Furever identification</p>
          <h1>Find this street dog</h1>
          <p>Upload a photo of one dog. We check the dog itself, not the background, against the shared registry.</p>
        </div>
        <Link className="registry-secondary-link" to="/registry">Browse registry</Link>
      </section>

      <section className="registry-tool-card">
        <div className="registry-upload-grid">
          <div className="registry-preview" aria-label={file ? "Selected dog photo" : "No photo selected"}>
            {preview ? <img src={preview} alt="Selected dog" /> : <span aria-hidden="true">🐕</span>}
          </div>
          <div className="registry-upload-copy">
            <label className="registry-file-label" htmlFor="match-photo">
              <span>Dog photo</span>
              <input id="match-photo" type="file" disabled={searching} accept="image/jpeg,image/png,image/webp,image/heic" capture="environment" aria-describedby="match-photo-help" onChange={e => {
                const nextFile = e.target.files?.[0];
                if (previewUrl.current) URL.revokeObjectURL(previewUrl.current);
                previewUrl.current = nextFile ? URL.createObjectURL(nextFile) : "";
                setPreview(previewUrl.current);
                setFile(nextFile);
                setResult(undefined);
                setMessage("");
              }} />
              <strong>{file ? file.name : "Choose a photo"}</strong>
            </label>
            <p className="registry-help" id="match-photo-help">Use a well-lit photo where one dog fills most of the frame. People, scenery, or multiple prominent dogs are rejected instead of guessed.</p>
            <LoadingStatus active={searching} title="Checking for a match" detail="Examining the photo against the shared registry." />
            <button className="registry-primary-button" type="button" onClick={search} disabled={searching} aria-busy={searching}>
              {searching ? "Checking the registry…" : "Identify dog"}
            </button>
          </div>
        </div>
        {message && <p className="registry-alert" role="alert">{message}</p>}
      </section>

      {result && (
        <section ref={resultRef} tabIndex={-1} className={`registry-match-result registry-match-${result.state}`} aria-live="polite" aria-labelledby="match-result-heading">
          <div className="registry-result-heading">
            <div>
              <p className="eyebrow">Identification result</p>
              <h2 id="match-result-heading">{result.state === "candidates" ? "Possible registry match" : result.state === "needs_confirmation" ? "Needs a human check" : "No safe match found"}</h2>
            </div>
            <span className="registry-confidence">Dog detected · {Math.round(result.dog_confidence * 100)}%</span>
          </div>
          <p>{result.message}</p>
          {result.candidates.length > 0 && <div className="registry-match-list">
            {result.candidates.map(candidate => (
              <article className="registry-match-card" key={candidate.dog_id}>
                <div>
                  <span className="registry-result-code">{candidate.public_code}</span>
                  <h3>{candidate.display_name || "Unnamed street dog"}</h3>
                  <p>Visual similarity: <strong>{Math.round(candidate.score * 100)}%</strong></p>
                </div>
                <div className="registry-match-actions">
                  <Link className="registry-primary-link" to={`/registry/dogs/${candidate.dog_id}`}>Open passport</Link>
                  <Link className="registry-secondary-link" to={`/registry/dogs/${candidate.dog_id}/chat`}>Ask the care assistant about this dog</Link>
                </div>
              </article>
            ))}
          </div>}
          {result.state === "new_or_uncertain" && <Link className="registry-primary-link" to="/report">Register as a new dog</Link>}
        </section>
      )}
      <p className="registry-disclaimer">Automatic matching is a suggestion. Always compare visible marks before adding a sighting, and contact a rescue or vet when the dog appears seriously unwell.</p>
    </div>
  );
}
