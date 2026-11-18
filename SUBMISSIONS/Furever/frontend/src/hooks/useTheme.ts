/**
 * Theme state.
 *
 * UI_SPEC.md section 3.1: light is the primary experience. The app opens in light mode
 * even when the operating system reports a dark preference - honouring
 * `prefers-color-scheme` on first load would put a large share of visitors straight into
 * dark mode, which contradicts light being primary. Dark is opt-in and then remembered.
 *
 * Storage access is wrapped because it throws outright in some contexts (private windows,
 * browsers configured to block site data). A theme is a convenience; it must never be
 * able to break the page.
 */

import { useCallback, useEffect, useState } from "react";

export type Theme = "light" | "dark";

const STORAGE_KEY = "ivp-theme";
const DEFAULT_THEME: Theme = "light";

function readStoredTheme(): Theme {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored === "light" || stored === "dark") return stored;
  } catch {
    // Storage unavailable - fall through to the default.
  }
  return DEFAULT_THEME;
}

function persistTheme(theme: Theme): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, theme);
  } catch {
    // Non-fatal: the choice simply will not survive a reload.
  }
}

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(readStoredTheme);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    persistTheme(theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((current) => (current === "light" ? "dark" : "light"));
  }, []);

  return { theme, setTheme, toggleTheme };
}
