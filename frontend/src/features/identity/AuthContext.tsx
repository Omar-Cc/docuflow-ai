import * as React from "react";
import { useQueryClient } from "@tanstack/react-query";
import { docuFlowApi, type DocuFlowApiClient } from "@/api/endpoints";
import { ApiError, isApiError } from "@/api/errors";
import { queryKeys } from "@/api/query-keys";
import { sessionTokenStore } from "@/api/session-token";
import { clearAllCreatedDraftNotices } from "@/features/intake/draft-notice";
import type { Actor, LoginRequest } from "@/types/contracts";
import {
  AuthContext,
  type AuthContextValue,
  type AuthStatus,
  type SessionNotice,
} from "./auth-context";

export interface AuthProviderProps {
  apiClient?: DocuFlowApiClient;
  children: React.ReactNode;
}

type InvalidationReason = "expired" | "logged_out" | "silent";

const EXPIRED_SESSION_MESSAGE =
  "Tu sesión ha expirado o dejó de ser válida. Inicia sesión nuevamente para continuar.";

const LOGGED_OUT_MESSAGE =
  "Cerraste sesión correctamente. La sesión activa y los datos en caché de este navegador fueron eliminados.";

/**
 * Authoritative client-side authentication provider backed by DocuIdentity:
 * - POST /api/v1/auth/login
 * - GET /api/v1/auth/me
 *
 * Security guarantees:
 * - JWT stays exclusively in RAM via sessionTokenStore (never Web Storage, IndexedDB, cookies, or URLs).
 * - Never trusts decoded JWT claims as authorization source; hydrates Actor from GET /api/v1/auth/me.
 * - Client-side logout never calls a non-existent /auth/logout endpoint; immediately aborts in-flight
 *   requests, clears RAM token, clears TanStack Query cache, resets user state, and blocks late responses
 *   via a monotonic session generation guard.
 * - Enforces 15-minute expiration timer and uniform HTTP 401 invalidation.
 */
export function AuthProvider({ apiClient = docuFlowApi, children }: AuthProviderProps) {
  const queryClient = useQueryClient();

  const [status, setStatus] = React.useState<AuthStatus>(() =>
    sessionTokenStore.hasValidToken() ? "checking" : "unauthenticated",
  );
  const [actor, setActor] = React.useState<Actor | null>(null);
  const [expiresAtMs, setExpiresAtMs] = React.useState<number | null>(
    () => sessionTokenStore.get()?.expiresAtMs ?? null,
  );
  const [sessionEpoch, setSessionEpoch] = React.useState<number>(0);
  const [sessionNotice, setSessionNotice] = React.useState<SessionNotice | null>(null);

  const sessionVersionRef = React.useRef<number>(0);
  const sessionAbortControllerRef = React.useRef<AbortController>(new AbortController());
  const postLoginRedirectRef = React.useRef<string | null>(null);
  const statusRef = React.useRef<AuthStatus>(status);

  React.useEffect(() => {
    statusRef.current = status;
  }, [status]);

  const invalidateSession = React.useCallback(
    (reason: InvalidationReason) => {
      sessionVersionRef.current += 1;

      if (!sessionAbortControllerRef.current.signal.aborted) {
        sessionAbortControllerRef.current.abort();
      }
      sessionAbortControllerRef.current = new AbortController();

      sessionTokenStore.clear();
      clearAllCreatedDraftNotices();
      postLoginRedirectRef.current = null;

      void queryClient.cancelQueries();
      queryClient.clear();

      setActor(null);
      setExpiresAtMs(null);
      setStatus("unauthenticated");
      setSessionEpoch((prev) => prev + 1);

      if (reason === "expired") {
        setSessionNotice({ kind: "expired", message: EXPIRED_SESSION_MESSAGE });
      } else if (reason === "logged_out") {
        setSessionNotice({ kind: "logged_out", message: LOGGED_OUT_MESSAGE });
      } else {
        setSessionNotice(null);
      }
    },
    [queryClient],
  );

  // Connect active session abort signal & HTTP 401 listener to the HTTP client.
  React.useEffect(() => {
    apiClient.setSessionSignalProvider(() => sessionAbortControllerRef.current.signal);

    const unsubscribe = apiClient.subscribeUnauthorized(({ accessTokenUsed }) => {
      const currentToken = sessionTokenStore.getAccessToken();
      // Ignore stale 401 responses from an already-replaced session token.
      if (accessTokenUsed !== null && currentToken !== null && accessTokenUsed !== currentToken) {
        return;
      }
      if (statusRef.current === "authenticated" || statusRef.current === "checking") {
        invalidateSession("expired");
      }
    });

    return () => {
      unsubscribe();
      apiClient.setSessionSignalProvider(null);
    };
  }, [apiClient, invalidateSession]);

  // Initial session verification when a valid token is already in RAM (never from persistent storage).
  React.useEffect(() => {
    const existingToken = sessionTokenStore.get();
    if (!existingToken) {
      return;
    }

    const checkVersion = sessionVersionRef.current + 1;
    sessionVersionRef.current = checkVersion;

    if (!sessionAbortControllerRef.current.signal.aborted) {
      sessionAbortControllerRef.current.abort();
    }
    const controller = new AbortController();
    sessionAbortControllerRef.current = controller;

    let cancelled = false;

    void queryClient
      .fetchQuery({
        queryKey: queryKeys.me,
        staleTime: 0,
        retry: false,
        queryFn: async ({ signal }) => {
          const response = await apiClient.getMe({ signal });
          if (cancelled || sessionVersionRef.current !== checkVersion) {
            throw new ApiError({
              status: 0,
              code: "REQUEST_ABORTED",
              message: "Verificación de sesión cancelada.",
            });
          }
          return response.data;
        },
      })
      .then((verifiedActor) => {
        if (cancelled || sessionVersionRef.current !== checkVersion) {
          return;
        }
        const liveToken = sessionTokenStore.get();
        if (!liveToken) {
          invalidateSession("expired");
          return;
        }
        setActor(verifiedActor);
        setExpiresAtMs(liveToken.expiresAtMs);
        setStatus("authenticated");
      })
      .catch((error: unknown) => {
        if (cancelled || sessionVersionRef.current !== checkVersion) {
          return;
        }
        if (isApiError(error) && error.isAborted) {
          return;
        }
        invalidateSession(isApiError(error) && error.isUnauthorized ? "expired" : "silent");
      });

    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [apiClient, invalidateSession, queryClient]);

  // Enforce 15-minute session expiration timer strictly in memory.
  React.useEffect(() => {
    if (status !== "authenticated" || expiresAtMs === null) {
      return;
    }

    const remainingMs = Math.max(0, expiresAtMs - Date.now());
    const timeoutId = window.setTimeout(() => {
      invalidateSession("expired");
    }, remainingMs);

    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [status, expiresAtMs, invalidateSession]);

  const login = React.useCallback(
    async (credentials: LoginRequest): Promise<Actor> => {
      const attemptVersion = sessionVersionRef.current + 1;
      sessionVersionRef.current = attemptVersion;

      if (!sessionAbortControllerRef.current.signal.aborted) {
        sessionAbortControllerRef.current.abort();
      }
      const attemptController = new AbortController();
      sessionAbortControllerRef.current = attemptController;

      sessionTokenStore.clear();
      void queryClient.cancelQueries();
      queryClient.clear();
      setSessionNotice(null);

      try {
        const loginResponse = await apiClient.login(credentials, {
          signal: attemptController.signal,
        });

        if (sessionVersionRef.current !== attemptVersion) {
          throw new ApiError({
            status: 0,
            code: "REQUEST_ABORTED",
            message: "El inicio de sesión fue cancelado.",
          });
        }

        const storedToken = sessionTokenStore.set(
          loginResponse.data.accessToken,
          loginResponse.data.expiresInSeconds,
        );

        const verifiedActor = await queryClient.fetchQuery({
          queryKey: queryKeys.me,
          staleTime: 0,
          retry: false,
          queryFn: async ({ signal }) => {
            const meResponse = await apiClient.getMe({ signal });
            if (sessionVersionRef.current !== attemptVersion) {
              throw new ApiError({
                status: 0,
                code: "REQUEST_ABORTED",
                message: "La carga de identidad fue cancelada.",
              });
            }
            return meResponse.data;
          },
        });

        if (sessionVersionRef.current !== attemptVersion) {
          sessionTokenStore.clear();
          queryClient.clear();
          throw new ApiError({
            status: 0,
            code: "REQUEST_ABORTED",
            message: "La sesión fue cerrada antes de finalizar la autenticación.",
          });
        }

        setActor(verifiedActor);
        setExpiresAtMs(storedToken.expiresAtMs);
        setStatus("authenticated");
        setSessionEpoch((prev) => prev + 1);
        return verifiedActor;
      } catch (error) {
        if (sessionVersionRef.current === attemptVersion) {
          sessionTokenStore.clear();
          void queryClient.cancelQueries();
          queryClient.clear();
          setActor(null);
          setExpiresAtMs(null);
          setStatus("unauthenticated");
        }
        throw error;
      }
    },
    [apiClient, queryClient],
  );

  const logout = React.useCallback(() => {
    invalidateSession("logged_out");
  }, [invalidateSession]);

  const refreshSession = React.useCallback(async (): Promise<Actor | null> => {
    const currentVersion = sessionVersionRef.current;
    const token = sessionTokenStore.get();
    if (!token) {
      invalidateSession("expired");
      return null;
    }

    try {
      const verifiedActor = await queryClient.fetchQuery({
        queryKey: queryKeys.me,
        staleTime: 0,
        retry: false,
        queryFn: async ({ signal }) => {
          const response = await apiClient.getMe({ signal });
          if (sessionVersionRef.current !== currentVersion) {
            throw new ApiError({
              status: 0,
              code: "REQUEST_ABORTED",
              message: "La verificación fue descartada por cierre de sesión.",
            });
          }
          return response.data;
        },
      });

      if (sessionVersionRef.current !== currentVersion) {
        return null;
      }

      setActor(verifiedActor);
      setStatus("authenticated");
      return verifiedActor;
    } catch (error) {
      if (sessionVersionRef.current !== currentVersion) {
        return null;
      }
      if (isApiError(error) && error.isUnauthorized) {
        invalidateSession("expired");
        return null;
      }
      throw error;
    }
  }, [apiClient, invalidateSession, queryClient]);

  const clearSessionNotice = React.useCallback(() => {
    setSessionNotice(null);
  }, []);

  const setPostLoginRedirect = React.useCallback((path: string | null) => {
    if (!path || path === "/login") {
      postLoginRedirectRef.current = null;
      return;
    }
    postLoginRedirectRef.current = path;
  }, []);

  const consumePostLoginRedirect = React.useCallback((): string | null => {
    const target = postLoginRedirectRef.current;
    postLoginRedirectRef.current = null;
    return target;
  }, []);

  const value = React.useMemo<AuthContextValue>(
    () => ({
      status,
      actor,
      role: actor?.role ?? null,
      isAuthenticated: status === "authenticated" && actor !== null,
      isChecking: status === "checking",
      expiresAtMs,
      sessionEpoch,
      sessionNotice,
      apiClient,
      login,
      logout,
      refreshSession,
      clearSessionNotice,
      setPostLoginRedirect,
      consumePostLoginRedirect,
    }),
    [
      status,
      actor,
      expiresAtMs,
      sessionEpoch,
      sessionNotice,
      apiClient,
      login,
      logout,
      refreshSession,
      clearSessionNotice,
      setPostLoginRedirect,
      consumePostLoginRedirect,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
