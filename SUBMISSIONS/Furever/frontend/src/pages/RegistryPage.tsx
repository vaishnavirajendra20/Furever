import { useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import { LoadingStatus } from "../components/LoadingStatus";
import { api, ApiError } from "../lib/api";
import type { RegistrySearchResult } from "../lib/api";
import { RegistryMatchPage } from "./RegistryMatchPage";

export function RegistryPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<RegistrySearchResult[]>([]);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const inFlight = useRef(false);

  async function search(event: FormEvent) {
    event.preventDefault();
    if (inFlight.current) return;
    inFlight.current = true;
    setLoading(true);
    setHasSearched(true);
    setMessage("");
    try {
      setResults((await api.registrySearch(query)).results);
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "The registry could not be searched.");
    } finally {
      inFlight.current = false;
      setLoading(false);
    }
  }

  return (
    <div className="registry-page">
      <header className="registry-heading">
        <div className="registry-heading-copy">
          <p className="eyebrow">Furever community registry</p>
          <h1>Find a street dog</h1>
          <p>Search by registry code, name, or a neighbourhood alias to open a shared care passport.</p>
        </div>
        <Link className="registry-primary-link" to="/report">Add a sighting</Link>
        <div className="clay-sculpture" aria-hidden="true">
          <span className="clay-sculpture-orb" />
          <span className="clay-sculpture-paw"><i /><i /><i /><i /><b /></span>
          <span className="clay-sculpture-small" />
        </div>
      </header>
      <form className="registry-search" onSubmit={search} aria-label="Search the community registry">
        <label htmlFor="registry-query">Search the registry</label>
        <div className="registry-search-row">
          <input id="registry-query" disabled={loading} value={query} onChange={(event) => setQuery(event.target.value)} placeholder="FD-AB12CD34 or street name" />
          <button type="submit" disabled={loading} aria-busy={loading}>{loading ? "Searching…" : "Search"}</button>
        </div>
      </form>
      <LoadingStatus active={loading} title="Searching the registry" variant="inline" />
      {message && <p className="registry-message" role="alert">{message}</p>}
      <section aria-live="polite" aria-busy={loading} className="registry-results">
        {results.length === 0 && !loading && <p className="registry-empty">{hasSearched ? "No matching passports yet. Check the code or add a new sighting." : "Search by code or name to open a shared care passport."}</p>}
        {results.map((dog) => (
          <Link className="registry-result-card" to={`/registry/dogs/${dog.id}`} key={dog.id}>
            <span className="registry-result-code">{dog.public_code}</span>
            <strong>{dog.display_name || "Unnamed community dog"}</strong>
            <span>{dog.distinguishing_marks || "No distinguishing marks recorded yet."}</span>
            {dog.aliases.length > 0 && <small>Also known as {dog.aliases.join(", ")}</small>}
          </Link>
        ))}
      </section>
      <section className="registry-identification-section" aria-labelledby="identify-dog-heading">
        <div className="registry-section-heading">
          <div>
            <p className="eyebrow">Photo identification</p>
            <h2 id="identify-dog-heading">Identify a street dog by photo</h2>
            <p className="registry-help">Search by text above or upload one clear dog photo here. Both paths open the same shared registry passport.</p>
          </div>
        </div>
        <RegistryMatchPage embedded />
      </section>
    </div>
  );
}
