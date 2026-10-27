/**
 * Auth state shared across the app: the signed-in dog's token and profile.
 *
 * The context object lives here; the provider component lives in AuthProvider.tsx, because
 * a module that exports both a component and a hook breaks Vite's fast refresh (same
 * split as useAmbientRoot / AmbientLayer).
 */

import { createContext, useContext } from "react";

import type { DogProfile, ProfileUpdate, RegisterInput } from "../lib/dogsApi";

export type AuthStatus = "loading" | "authenticated" | "unauthenticated";

export interface AuthState {
  status: AuthStatus;
  dog: DogProfile | null;
  token: string | null;
  login: (loginId: string, password: string) => Promise<void>;
  register: (input: RegisterInput) => Promise<void>;
  logout: () => void;
  updateProfile: (patch: ProfileUpdate) => Promise<DogProfile>;
}

export const AuthContext = createContext<AuthState | null>(null);

export function useAuth(): AuthState {
  const value = useContext(AuthContext);
  if (value === null) throw new Error("useAuth must be used within an AuthProvider");
  return value;
}
