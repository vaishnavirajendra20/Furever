import { useEffect, useState } from "react";

export function OfflineBanner() {
  const [online, setOnline] = useState(() =>
    typeof navigator === "undefined" ? true : navigator.onLine,
  );

  useEffect(() => {
    const onlineAgain = () => setOnline(true);
    const offline = () => setOnline(false);
    window.addEventListener("online", onlineAgain);
    window.addEventListener("offline", offline);
    return () => {
      window.removeEventListener("online", onlineAgain);
      window.removeEventListener("offline", offline);
    };
  }, []);

  if (online) return null;
  return (
    <div className="offline-banner" role="status" aria-live="polite">
      You&apos;re offline. Existing care passports remain available. New sighting photos are queued on this device and retry when you reconnect.
    </div>
  );
}
