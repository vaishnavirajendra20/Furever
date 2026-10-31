import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./components/AuthProvider";
import { ClickPaw } from "./components/ClickPaw";
import { OfflineBanner } from "./components/OfflineBanner";
import { LoginPage } from "./pages/LoginPage";
import { TriagePage } from "./pages/TriagePage";
import { SightingCapturePage } from "./pages/SightingCapturePage";
import { RegistryMatchPage } from "./pages/RegistryMatchPage";
import { RegistryPage } from "./pages/RegistryPage";
import { RegistryProfilePage } from "./pages/RegistryProfilePage";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ClickPaw size={26} duration={500}>
          <OfflineBanner />
          <Routes>
            <Route path="/" element={<Navigate to="/registry" replace />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/report" element={<SightingCapturePage />} />
            <Route path="/find-dog" element={<RegistryMatchPage />} />
            <Route path="/registry" element={<RegistryPage />} />
            <Route path="/registry/dogs/:dogId" element={<RegistryProfilePage />} />
            <Route path="/registry/dogs/:dogId/chat" element={<TriagePage />} />
            {/*
             * The old private-pet dashboard is no longer part of Furever. Keep these
             * redirects only so bookmarks and stale links cannot strand a visitor in
             * the retired profile/history/medication experience.
             */}
            <Route path="/profile" element={<Navigate to="/registry" replace />} />
            <Route path="/result/*" element={<Navigate to="/registry" replace />} />
            <Route path="/assist/*" element={<Navigate to="/registry" replace />} />
            <Route path="/triage" element={<Navigate to="/registry" replace />} />
            <Route path="/history/*" element={<Navigate to="/registry" replace />} />
            <Route path="/scans/*" element={<Navigate to="/registry" replace />} />
            <Route path="/veterinarians/*" element={<Navigate to="/registry" replace />} />
            <Route path="/medication/*" element={<Navigate to="/registry" replace />} />
            <Route path="*" element={<Navigate to="/registry" replace />} />
          </Routes>
        </ClickPaw>
      </AuthProvider>
    </BrowserRouter>
  );
}
