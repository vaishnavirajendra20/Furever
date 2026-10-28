import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { Strands } from "../components/Strands";
import { useAuth } from "../hooks/useAuth";
import { scansApi, type Scan, type ScanPage } from "../lib/scansApi";

/** The scanner's honest standing note about OCR reliability. */
const ACCURACY_NOTE =
  "This is an automated read of the document. It can make mistakes, especially on " +
  "handwritten text, so always check the details against the original before relying on them.";

function confidencePercent(page: ScanPage): string | null {
  if (page.unreadable) return null;
  return page.ocr_confidence === null ? null : `${Math.round(page.ocr_confidence * 100)}%`;
}

interface PageEntry {
  file: File;
  url: string;
}

/**
 * Document scanner (Task 3.2). The "Add Vet Visit Results" entry point under AI Assist.
 *
 * The owner photographs or selects one or more pages of a veterinary document; each page is
 * OCR'd locally on the backend and the extracted text is shown for review. The original
 * image is preserved. Camera capture is offered through the browser's file input (which
 * opens the camera on mobile); crop/rotate are not yet implemented.
 */
export function ScanPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);

  const [pages, setPages] = useState<PageEntry[]>([]);
  const [scanning, setScanning] = useState(false);
  const [result, setResult] = useState<Scan | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Track the live object URLs so they can be revoked when the page unmounts.
  const pagesRef = useRef<PageEntry[]>(pages);
  useEffect(() => {
    pagesRef.current = pages;
  });
  useEffect(
    () => () => pagesRef.current.forEach((page) => URL.revokeObjectURL(page.url)),
    [],
  );

  const addFiles = (list: FileList | null) => {
    if (!list) return;
    const added = Array.from(list).map((file) => ({ file, url: URL.createObjectURL(file) }));
    setPages((current) => [...current, ...added]);
    setResult(null);
    setError(null);
  };

  const removeFile = (index: number) => {
    const page = pages[index];
    if (page) URL.revokeObjectURL(page.url);
    setPages((current) => current.filter((_, i) => i !== index));
    setResult(null);
  };

  const reset = () => {
    pages.forEach((page) => URL.revokeObjectURL(page.url));
    setPages([]);
    setResult(null);
    setError(null);
    if (inputRef.current) inputRef.current.value = "";
  };

  const scan = async () => {
    if (!token || pages.length === 0) return;
    setScanning(true);
    setError(null);
    setResult(null);
    try {
      setResult(await scansApi.upload(token, pages.map((page) => page.file)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="page">
      <div className="card flow-panel">
        <div className="flow-text">
          <h1 className="flow-heading">Add vet visit results</h1>
          <p className="muted">
            Photograph a prescription, discharge summary or report, or choose existing photos.
            The text is read on this device and shown below for you to review.
          </p>
        </div>
      </div>

      <div className="card flow-panel">
        {scanning && (
          <div className="strands-panel" role="status">
            <Strands count={20} speed={1} />
            <p className="strands-status">Reading and analysing the document…</p>
          </div>
        )}

        {result === null && (
          <>
            <input
              ref={inputRef}
              type="file"
              accept="image/*"
              multiple
              className="field-input"
              aria-label="Choose document pages"
              onChange={(e) => addFiles(e.target.files)}
            />

            {pages.length === 0 && (
              <p className="muted">Choose one or more pages of the document.</p>
            )}

            {pages.length > 0 && (
              <ul className="doc-page-grid">
                {pages.map((page, index) => (
                  <li key={`${page.file.name}-${index}`} className="doc-page-card">
                    <img src={page.url} alt={page.file.name} className="doc-page-thumb" />
                    <span className="doc-page-name">{page.file.name}</span>
                    <button
                      type="button"
                      className="btn btn-secondary doc-page-remove"
                      onClick={() => removeFile(index)}
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            )}

            <div className="flow-actions">
              <button
                type="button"
                className="btn btn-primary"
                disabled={pages.length === 0 || scanning}
                onClick={() => void scan()}
              >
                {scanning ? "Reading document…" : "Scan document"}
              </button>
              {pages.length > 0 && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={scanning}
                  onClick={reset}
                >
                  Clear
                </button>
              )}
            </div>
          </>
        )}

        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        {result !== null && (
          <>
            <p className="muted">{ACCURACY_NOTE}</p>
            <ol className="doc-page-grid">
              {result.pages.map((page) => (
                <li key={page.id} className="doc-page-card">
                  <span className="doc-page-number">Page {page.page_number}</span>
                  {page.unreadable ? (
                    <p className="muted">No text could be read from this page.</p>
                  ) : (
                    <>
                      <span className="doc-page-conf">
                        Read confidence: {confidencePercent(page) ?? "unknown"}
                      </span>
                      <pre className="doc-ocr-text">{page.ocr_text}</pre>
                    </>
                  )}
                </li>
              ))}
            </ol>

            <div className="flow-actions">
              <button type="button" className="btn btn-secondary" onClick={reset}>
                Scan another document
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => navigate(`/scans/${result.id}/review`)}
              >
                Review and confirm details
              </button>
            </div>
          </>
        )}
      </div>

      <div className="card flow-panel">
        <p className="muted">
          Not a document? You can also{" "}
          <Link to="/history/new">enter visit results by hand</Link>.
        </p>
      </div>
    </div>
  );
}
