import * as React from "react";
import type { DocuFlowApiClient } from "@/api/endpoints";
import type { Actor, HumanRole, LoginRequest } from "@/types/contracts";

export type AuthStatus = "checking" | "authenticated" | "unauthenticated";

export interface SessionNotice {
  readonly kind: "expired" | "logged_out";
  readonly message: string;
}

export interface AuthContextValue {
  readonly status: AuthStatus;
  readonly actor: Actor | null;
  readonly role: HumanRole | null;
  readonly isAuthenticated: boolean;
  readonly isChecking: boolean;
  readonly expiresAtMs: number | null;
  readonly sessionEpoch: number;
  readonly sessionNotice: SessionNotice | null;
  readonly apiClient: DocuFlowApiClient;
  readonly login: (credentials: LoginRequest) => Promise<Actor>;
  readonly logout: () => void;
  readonly refreshSession: () => Promise<Actor | null>;
  readonly clearSessionNotice: () => void;
  readonly setPostLoginRedirect: (path: string | null) => void;
  readonly consumePostLoginRedirect: () => string | null;
}

export const AuthContext = React.createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const ctx = React.useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth debe usarse dentro de <AuthProvider>.");
  }
  return ctx;
}
