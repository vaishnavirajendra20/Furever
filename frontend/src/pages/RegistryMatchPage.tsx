import { useState } from "react";

export function RegistryMatchPage() {
  const [file, setFile] = useState<File>();
  const [result, setResult] = useState<any>();
  const [message, setMessage] = useState("");
  const search = async () => {
    if (!file) return setMessage("Choose a photo first.");
    const body = new FormData(); body.append("file", file);
    const response = await fetch("/api/registry/match", { method: "POST", body });
    const data = await response.json();
    if (!response.ok) return setMessage(data.detail?.message ?? "The photo could not be searched.");
    setResult(data); setMessage("");
  };
  return <main className="capture-page"><section className="capture-card">
    <p className="eyebrow">Furever registry</p><h1>Find a dog</h1>
    <p>Results are suggestions only. Confirm the dog before adding a sighting.</p>
    <label>Photo<input type="file" accept="image/*" capture="environment" onChange={e => setFile(e.target.files?.[0])} /></label>
    <button type="button" onClick={search}>Search registry</button>
    {message && <p role="status">{message}</p>}
    {result && <div role="status"><h2>{result.state === "new_or_uncertain" ? "New or uncertain dog" : "Possible matches"}</h2>
      <p>No result is merged automatically.</p>{result.candidates.map((candidate: any) => <article key={candidate.dog_id}><strong>{candidate.public_code}</strong><span> similarity {candidate.score}</span></article>)}</div>}
  </section></main>;
}
