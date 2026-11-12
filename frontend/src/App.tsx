import { useEffect, useRef } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { AuthProvider } from "./components/AuthProvider";
import { OfflineBanner } from "./components/OfflineBanner";
import { MainNav } from "./components/MainNav";
import { LoginPage } from "./pages/LoginPage";
import { MyDogsPage } from "./pages/MyDogsPage";
import { OwnerLoginPage } from "./pages/OwnerLoginPage";
import { PrivateVeterinarianPage } from "./pages/PrivateVeterinarianPage";
import { PrivateDogPage } from "./pages/PrivateDogPage";
import { TriagePage } from "./pages/TriagePage";
import { SightingCapturePage } from "./pages/SightingCapturePage";
import { RegistryMatchPage } from "./pages/RegistryMatchPage";
import { RegistryPage } from "./pages/RegistryPage";
import { RegistryProfilePage } from "./pages/RegistryProfilePage";
import { FoundReportPage } from "./pages/FoundReportPage";
import { useSectionReveals } from "./hooks/useSectionReveals";

function RouteFocusShell() {
  const location = useLocation();
  const mainRef = useRef<HTMLDivElement>(null);
  useSectionReveals(mainRef, location.pathname);

  useEffect(() => {
    window.scrollTo(0, 0);
    mainRef.current?.focus({ preventScroll: true });
  }, [location.pathname]);

  return (
    <>
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <MainNav />
      <main id="main-content" ref={mainRef} tabIndex={-1}>
        <Routes>
          <Route path="/" element={<Navigate to="/registry" replace />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/owner-login" element={<OwnerLoginPage />} />
          <Route path="/veterinarian-portal" element={<PrivateVeterinarianPage />} />
          <Route path="/my-dogs" element={<MyDogsPage />} />
          <Route path="/my-dogs/:dogId" element={<PrivateDogPage />} />
          <Route path="/report" element={<SightingCapturePage />} />
          <Route path="/found-report" element={<FoundReportPage />} />
          <Route path="/find-dog" element={<RegistryMatchPage />} />
          <Route path="/registry" element={<RegistryPage />} />
          <Route path="/registry/dogs/:dogId" element={<RegistryProfilePage />} />
          <Route path="/registry/dogs/:dogId/chat" element={<TriagePage />} />
          <Route path="/profile" element={<Navigate to="/registry" replace />} />
          <Route path="/result/*" element={<Navigate to="/registry" replace />} />
          <Route path="/assist/*" element={<Navigate to="/registry" replace />} />
          <Route path="/triage" element={<TriagePage />} />
          <Route path="/history/*" element={<Navigate to="/registry" replace />} />
          <Route path="/scans/*" element={<Navigate to="/registry" replace />} />
          <Route path="/veterinarians/*" element={<Navigate to="/registry" replace />} />
          <Route path="/medication/*" element={<Navigate to="/registry" replace />} />
          <Route path="*" element={<Navigate to="/registry" replace />} />
        </Routes>
      </main>
    </>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <OfflineBanner />
        <RouteFocusShell />
      </AuthProvider>
    </BrowserRouter>
  );
}
