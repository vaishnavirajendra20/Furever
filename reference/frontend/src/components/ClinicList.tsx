import type { Clinic } from "../lib/vetApi";

/**
 * UI_SPEC.md section 5.7: cards with name, distance, address, emergency badge, call and
 * directions buttons, OSM attribution (rendered by the caller, once per search - see
 * `TriagePage.tsx`'s `VetFinder`).
 */
export function ClinicList({
  clinics,
  searchedRadiusKm,
}: {
  clinics: Clinic[];
  searchedRadiusKm: number;
}) {
  if (clinics.length === 0) {
    return (
      <p className="muted">
        No veterinary clinics found within {searchedRadiusKm} km. This can mean the area
        genuinely has sparse map coverage, not that none exist -{" "}
        <a
          href="https://www.google.com/maps/search/veterinary+clinic"
          target="_blank"
          rel="noreferrer"
        >
          search online
        </a>{" "}
        as a fallback.
      </p>
    );
  }

  return (
    <ul className="clinic-list">
      {clinics.map((clinic) => (
        <li key={clinic.id} className="clinic-card">
          <div className="clinic-card-header">
            <span className="clinic-name">{clinic.name}</span>
            {clinic.is_emergency && <span className="clinic-emergency-badge">Emergency</span>}
          </div>
          {clinic.address && <p className="muted">{clinic.address}</p>}
          <p className="muted">
            {clinic.distance_km < 1
              ? `${Math.round(clinic.distance_km * 1000)} m away`
              : `${clinic.distance_km.toFixed(1)} km away`}
            {clinic.open_now === true && " · Open now"}
            {clinic.open_now === false && " · Closed now"}
            {clinic.open_now === null && clinic.opening_hours_text && " · Hours vary, call ahead"}
          </p>
          <div className="clinic-card-actions">
            {clinic.phone && (
              <a className="btn btn-secondary" href={`tel:${clinic.phone}`}>
                Call
              </a>
            )}
            <a
              className="btn btn-secondary"
              href={clinic.directions_url}
              target="_blank"
              rel="noreferrer"
            >
              Directions
            </a>
            {clinic.website && (
              <a
                className="btn btn-secondary"
                href={clinic.website}
                target="_blank"
                rel="noreferrer"
              >
                Website
              </a>
            )}
          </div>
        </li>
      ))}
    </ul>
  );
}
