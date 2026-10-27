/**
 * Owns the signed-in dog's token and profile, and exposes login/register/logout/update.
 *
 * The token is persisted to localStorage so a page reload does not drop the login. On
 * mount, a stored token is revalidated against the backend (`GET /dogs/me`) rather than
 * trusted blindly, so a stale or revoked token falls back to signed-out.
 */

import { useCallback, useEffect, useState, type ReactNode } from "react";

import { AuthContext, type AuthState, type AuthStatus } from "../hooks/useAuth";
import { dogsApi, type DogProfile, type ProfileUpdate, type RegisterInput } from "../lib/dogsApi";

const TOKEN_KEY = "ivp-auth-token";

function readToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function persistToken(token: string | null): void {
  try {
    if (token === null) window.localStorage.removeItem(TOKEN_KEY);
    else window.localStorage.setItem(TOKEN_KEY, token);
  } catch {
    // Non-fatal: the login simply will not survive a reload.
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  // "loading" only while a stored token is being revalidated; with no token we already
  // know we are signed out.
  const [status, setStatus] = useState<AuthStatus>(() =>
    readToken() === null ? "unauthenticated" : "loading",
  );
  const [dog, setDog] = useState<DogProfile | null>(null);
  const [token, setToken] = useState<string | null>(readToken);

  useEffect(() => {
    const stored = readToken();
    if (stored === null) return;
    let cancelled = false;
    dogsApi
      .me(stored)
      .then((profile) => {
        if (cancelled) return;
        setToken(stored);
        setDog(profile);
        setStatus("authenticated");
      })
      .catch(() => {
        if (cancelled) return;
        persistToken(null);
        setToken(null);
        setStatus("unauthenticated");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const adopt = useCallback((nextToken: string, profile: DogProfile) => {
    persistToken(nextToken);
    setToken(nextToken);
    setDog(profile);
    setStatus("authenticated");
  }, []);

  const login = useCallback(
    async (loginId: string, password: string) => {
      const result = await dogsApi.login(loginId, password);
      adopt(result.token, result.dog);
    },
    [adopt],
  );

  const register = useCallback(
    async (input: RegisterInput) => {
      const result = await dogsApi.register(input);
      adopt(result.token, result.dog);
    },
    [adopt],
  );

  const logout = useCallback(() => {
    persistToken(null);
    setToken(null);
    setDog(null);
    setStatus("unauthenticated");
  }, []);

  const updateProfile = useCallback(
    async (patch: ProfileUpdate) => {
      if (token === null) throw new Error("Not signed in.");
      const profile = await dogsApi.update(token, patch);
      setDog(profile);
      return profile;
    },
    [token],
  );

  const value: AuthState = { status, dog, token, login, register, logout, updateProfile };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
