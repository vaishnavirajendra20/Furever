import { useEffect, useRef } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { AuthProvider } from "./components/AuthProvider";
import { OfflineBanner } from "./components/OfflineBanner";
import { MainNav } from "./components/MainNav";
import { LoginPage } from "./pages/LoginPage";
import { SignInPage } from "./pages/SignInPage";
import { MyDogsPage } from "./pages/MyDogsPage";
import { OwnerLoginPage } from "./pages/OwnerLoginPage";
import { PrivateVeterinarianPage } from "./pages/PrivateVeterinarianPage";
import { PrivateDogPage } from "./pages/PrivateDogPage";
import { PrivateDogTimelinePage } from "./pages/PrivateDogTimelinePage";
import { TriagePage } from "./pages/TriagePage";
import { SightingCapturePage } from "./pages/SightingCapturePage";
import { RegistryPage } from "./pages/RegistryPage";
import { RegistryProfilePage } from "./pages/RegistryProfilePage";
import { RegistryFollowPage } from "./pages/RegistryFollowPage";
import { FoundReportPage } from "./pages/FoundReportPage";
import { useSectionReveals } from "./hooks/useSectionReveals";
import { useAuth } from "./hooks/useAuth";
import { LoadingStatus } from "./components/LoadingStatus";

function RouteFocusShell() {
  const location = useLocation();
  const { status: authStatus } = useAuth();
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
        {authStatus === "loading" && <LoadingStatus active title="Checking your sign-in" detail="Revalidating your account session before showing private actions." variant="inline" />}
        <Routes>
          <Route path="/" element={<Navigate to="/registry" replace />} />
          <Route path="/login" element={<SignInPage />} />
          <Route path="/contributor-login" element={<LoginPage />} />
          <Route path="/owner-login" element={<OwnerLoginPage />} />
          <Route path="/veterinarian-portal" element={<PrivateVeterinarianPage />} />
          <Route path="/my-dogs" element={<MyDogsPage />} />
          <Route path="/my-dogs/:dogId" element={<PrivateDogPage />} />
          <Route path="/my-dogs/:dogId/timeline" element={<PrivateDogTimelinePage />} />
          <Route path="/report" element={<SightingCapturePage />} />
          <Route path="/found-report" element={<FoundReportPage />} />
          <Route path="/find-dog" element={<Navigate to="/registry" replace />} />
          <Route path="/registry" element={<RegistryPage />} />
          <Route path="/registry/dogs/:dogId" element={<RegistryProfilePage />} />
          <Route path="/registry/follows/:trackingToken" element={<RegistryFollowPage />} />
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
