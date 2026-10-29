import { FormEvent, useState } from "react";

export function SightingCapturePage() {
  const [file, setFile] = useState<File | null>(null);
  const [workflow, setWorkflow] = useState("new");
  const [code, setCode] = useState("");
  const [neighbourhood, setNeighbourhood] = useState("");
  const [consent, setConsent] = useState(false);
  const [message, setMessage] = useState("");
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!file) return setMessage("Choose a photo first.");
    const body = new FormData(); body.append("file", file); body.append("workflow", workflow);
    if (workflow === "existing") body.append("public_code", code);
    if (neighbourhood) body.append("location_label", neighbourhood);
    body.append("location_consent", String(consent));
    const response = await fetch("/registry/sightings", { method: "POST", body });
    const data = await response.json();
    setMessage(response.ok ? `Sighting saved. Registry code: ${data.public_code}` : data.detail?.message ?? "Could not save the sighting.");
  };
  return <main className="capture-page">
    <section className="capture-card">
      <p className="eyebrow">Furever community registry</p><h1>Report a street dog</h1>
      <p>Share one photo so neighbours and rescuers can build a safer care history.</p>
      <form onSubmit={submit}>
        <label>Dog photo<input type="file" accept="image/jpeg,image/png,image/webp,image/heic" capture="environment" onChange={e => setFile(e.target.files?.[0] ?? null)} /></label>
        <fieldset><legend>Which dog is this?</legend><label><input type="radio" checked={workflow === "new"} onChange={() => setWorkflow("new")} /> New dog</label><label><input type="radio" checked={workflow === "existing"} onChange={() => setWorkflow("existing")} /> Existing registry dog</label></fieldset>
        {workflow === "existing" && <label>Registry code<input value={code} onChange={e => setCode(e.target.value)} placeholder="FD-AB12CD34" /></label>}
        <label>Neighbourhood (recommended)<input value={neighbourhood} onChange={e => setNeighbourhood(e.target.value)} placeholder="Area or landmark" /></label>
        <label className="consent"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> I consent to storing an approximate location, not my precise GPS.</label>
        <button type="submit">Save pending sighting</button>
      </form>{message && <p role="status">{message}</p>}
    </section>
  </main>;
}
