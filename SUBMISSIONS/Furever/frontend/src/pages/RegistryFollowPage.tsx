import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ApiError, api } from "../lib/api";

/** Passwordless management page for one street-dog tracking link. */
export function RegistryFollowPage() {
  const { trackingToken = "" } = useParams();
  const [follow, setFollow] = useState<Awaited<ReturnType<typeof api.getRegistryFollow>>>();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [revoked, setRevoked] = useState(false);

  useEffect(() => {
    if (!trackingToken) return;
    api.getRegistryFollow(trackingToken).then(setFollow).catch((error: unknown) => {
      setMessage(error instanceof ApiError ? error.message : "This tracking link could not be loaded.");
    });
  }, [trackingToken]);

  const updateNotifications = async (enabled: boolean) => {
    setBusy(true);
    setMessage("");
    try {
      const result = await api.updateRegistryFollow(trackingToken, enabled);
      setFollow((current) => current ? { ...current, notifications_enabled: result.notifications_enabled } : current);
      setMessage(enabled ? "Care updates are enabled for this street dog." : "Care updates are paused for this street dog.");
    } catch (error: unknown) {
      setMessage(error instanceof ApiError ? error.message : "The tracking settings could not be saved.");
    } finally {
      setBusy(false);
    }
  };

  const revoke = async () => {
    if (!window.confirm("Stop tracking this street dog? This link cannot be restored afterward.")) return;
    setBusy(true);
    setMessage("");
    try {
      await api.revokeRegistryFollow(trackingToken);
      setMessage("Tracking stopped. This passwordless link has been revoked.");
      setRevoked(true);
      setFollow(undefined);
    } catch (error: unknown) {
      setMessage(error instanceof ApiError ? error.message : "The tracking link could not be revoked.");
    } finally {
      setBusy(false);
    }
  };

  if (revoked) {
    return <div className="registry-page registry-follow-page"><section className="registry-tool-card" role="status" aria-live="polite"><p className="eyebrow">Tracking stopped</p><h1>This link has been revoked</h1><p>{message}</p><Link className="registry-secondary-link" to="/registry">Back to registry</Link></section></div>;
  }

  if (message && !follow) {
    return <div className="registry-page registry-follow-page"><p className="registry-message" role="alert">{message}</p><Link className="registry-secondary-link" to="/registry">Back to registry</Link></div>;
  }

  if (!follow) {
    return <div className="registry-page registry-follow-page" role="status" aria-live="polite"><p>Loading tracking link…</p><div className="passport-skeleton" aria-hidden="true"><div className="passport-skeleton-section"><span /><span /><span /></div></div></div>;
  }

  return (
    <div className="registry-page registry-follow-page">
      <Link className="registry-back" to={`/registry/dogs/${follow.dog_id}`}>← Back to street-dog profile</Link>
      <section className="registry-tool-card" aria-labelledby="follow-heading">
        <p className="eyebrow">Passwordless street-dog tracking</p>
        <h1 id="follow-heading">{follow.display_name || "Unnamed community dog"}</h1>
        <p className="registry-code">{follow.public_code}</p>
        <p>This link tracks a shared street-dog record only. It does not sign you into a private pet account or reveal an owner’s contact details.</p>
        <div className="registry-follow-controls">
          <button className="registry-secondary-link" type="button" disabled={busy} onClick={() => void updateNotifications(!follow.notifications_enabled)}>
            {follow.notifications_enabled ? "Pause care updates" : "Enable care updates"}
          </button>
          <button className="registry-danger-link" type="button" disabled={busy} onClick={() => void revoke()}>Stop tracking</button>
        </div>
        {message && <p className="registry-message" role="status" aria-live="polite">{message}</p>}
      </section>
    </div>
  );
}
