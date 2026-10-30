import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./components/AuthProvider";
import { ClickPaw } from "./components/ClickPaw";
import { OfflineBanner } from "./components/OfflineBanner";
import { Sidebar } from "./components/Sidebar";
import { useAuth } from "./hooks/useAuth";
import { AssistPage } from "./pages/AssistPage";
import { AssessmentDetailPage } from "./pages/AssessmentDetailPage";
import { ExtractionReviewPage } from "./pages/ExtractionReviewPage";
import { HistoryDetailPage } from "./pages/HistoryDetailPage";
import { HistoryPage } from "./pages/HistoryPage";
import { LoginPage } from "./pages/LoginPage";
import { MedicationDetailPage } from "./pages/MedicationDetailPage";
import { MedicationPage } from "./pages/MedicationPage";
import { NewMedicationPage } from "./pages/NewMedicationPage";
import { NewVisitPage } from "./pages/NewVisitPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ScanPage } from "./pages/ScanPage";
import { TriagePage } from "./pages/TriagePage";
import { VetProfilePage } from "./pages/VetProfilePage";
import { SightingCapturePage } from "./pages/SightingCapturePage";
import { RegistryMatchPage } from "./pages/RegistryMatchPage";
import { RegistryPage } from "./pages/RegistryPage";
import { RegistryProfilePage } from "./pages/RegistryProfilePage";

/**
 * Guards every dog-scoped route. After login the dog's profile is the landing screen;
 * before login the main interface is not reachable at all.
 */
function RequireAuth() {
  const { status } = useAuth();
  if (status === "loading") return null;
  if (status !== "authenticated") return <Navigate to="/login" replace />;
  return <Outlet />;
}

/**
 * The signed-in application shell: a persistent left navigation plus the main content
 * area. The Dog Profile is the authenticated landing page (the automated breed-
 * identification flow has been removed from the product).
 */
function Shell() {
  return (
    <div className="app-shell">
      <Sidebar />
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <main className="app-main" id="main-content" tabIndex={-1}>
        <Outlet />
      </main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ClickPaw size={26} duration={500}>
          <OfflineBanner />
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/report" element={<SightingCapturePage />} />
            <Route path="/find-dog" element={<RegistryMatchPage />} />
            <Route path="/registry" element={<RegistryPage />} />
            <Route path="/registry/dogs/:dogId" element={<RegistryProfilePage />} />
            <Route path="/registry/dogs/:dogId/chat" element={<TriagePage />} />
            <Route element={<RequireAuth />}>
              <Route element={<Shell />}>
                {/* The authenticated default route is the Dog Profile. The old `/` and
                    `/result` breed-identification routes are removed and any stale link
                    is redirected safely to the profile. */}
                <Route index element={<Navigate to="/profile" replace />} />
                <Route path="/result/:analysisId?" element={<Navigate to="/profile" replace />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/assist" element={<AssistPage />} />
                <Route path="/assist/scan" element={<ScanPage />} />
                <Route path="/scans/:scanId/review" element={<ExtractionReviewPage />} />
                <Route path="/triage" element={<TriagePage />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/history/new" element={<NewVisitPage />} />
                <Route path="/history/assessment/:assessmentId" element={<AssessmentDetailPage />} />
                <Route path="/history/:visitId" element={<HistoryDetailPage />} />
                <Route path="/veterinarians/:vetId" element={<VetProfilePage />} />
                <Route path="/medication" element={<MedicationPage />} />
                <Route path="/medication/new" element={<NewMedicationPage />} />
                <Route path="/medication/:medicationId" element={<MedicationDetailPage />} />
                <Route path="*" element={<Navigate to="/profile" replace />} />
              </Route>
            </Route>
          </Routes>
        </ClickPaw>
      </AuthProvider>
    </BrowserRouter>
  );
}
