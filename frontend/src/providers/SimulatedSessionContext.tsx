import * as React from "react";
import { useQueryClient } from "@tanstack/react-query";
import { sessionTokenStore } from "@/api/session-token";
import { MOCK_ACTORS } from "@/fixtures/mock-contracts";
import type { Actor, HumanRole } from "@/types/contracts";

export interface SimulatedSessionContextValue {
  actor: Actor;
  role: HumanRole;
  isSimulated: true;
  sessionExpiresInSeconds: 900;
  hasInMemoryToken: boolean;
  switchRole: (role: HumanRole) => void;
  simulateLogout: () => void;
  restoreDemoSession: (role?: HumanRole) => void;
}

const SimulatedSessionContext = React.createContext<SimulatedSessionContextValue | null>(null);

export interface SimulatedSessionProviderProps {
  initialRole?: HumanRole;
  children: React.ReactNode;
}

/**
 * Foundation-only simulated session context for IMP-006.
 *
 * - Models the 3 contractual human roles (SOLICITANTE, EVALUADOR, ADMINISTRADOR).
 * - Mirrors D03 cache-clearing discipline on role switch or logout (never uses localStorage).
 * - Will be replaced by live POST /api/v1/auth/login + GET /api/v1/auth/me in IMP-009.
 */
export function SimulatedSessionProvider({
  initialRole = "ADMINISTRADOR",
  children,
}: SimulatedSessionProviderProps) {
  const queryClient = useQueryClient();
  const [role, setRole] = React.useState<HumanRole>(initialRole);
  const [hasInMemoryToken, setHasInMemoryToken] = React.useState<boolean>(true);

  React.useEffect(() => {
    // Store an unmistakably synthetic dev placeholder only in RAM (never Web Storage).
    sessionTokenStore.set(`mock-dev-session.${role.toLowerCase()}.placeholder`, 900);
    return () => {
      sessionTokenStore.clear();
    };
  }, [role]);

  const switchRole = React.useCallback(
    (nextRole: HumanRole) => {
      sessionTokenStore.clear();
      queryClient.clear();
      setRole(nextRole);
      sessionTokenStore.set(`mock-dev-session.${nextRole.toLowerCase()}.placeholder`, 900);
      setHasInMemoryToken(true);
    },
    [queryClient],
  );

  const simulateLogout = React.useCallback(() => {
    sessionTokenStore.clear();
    queryClient.clear();
    setHasInMemoryToken(false);
  }, [queryClient]);

  const restoreDemoSession = React.useCallback(
    (nextRole?: HumanRole) => {
      const targetRole = nextRole ?? role;
      setRole(targetRole);
      sessionTokenStore.set(`mock-dev-session.${targetRole.toLowerCase()}.placeholder`, 900);
      setHasInMemoryToken(true);
    },
    [role],
  );

  const value = React.useMemo<SimulatedSessionContextValue>(
    () => ({
      actor: MOCK_ACTORS[role],
      role,
      isSimulated: true,
      sessionExpiresInSeconds: 900,
      hasInMemoryToken,
      switchRole,
      simulateLogout,
      restoreDemoSession,
    }),
    [role, hasInMemoryToken, switchRole, simulateLogout, restoreDemoSession],
  );

  return (
    <SimulatedSessionContext.Provider value={value}>{children}</SimulatedSessionContext.Provider>
  );
}

export function useSimulatedSession(): SimulatedSessionContextValue {
  const ctx = React.useContext(SimulatedSessionContext);
  if (!ctx) {
    throw new Error("useSimulatedSession debe usarse dentro de <SimulatedSessionProvider>.");
  }
  return ctx;
}
