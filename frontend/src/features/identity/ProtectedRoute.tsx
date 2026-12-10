import * as React from "react";
import { useNavigate, useRouterState } from "@tanstack/react-router";
import { LoadingState } from "@/components/shared/LoadingState";
import { useAuth } from "./auth-context";

export interface ProtectedRouteProps {
  children: React.ReactNode;
}

/**
 * Enforces an authenticated session before rendering workspace routes.
 * - Shows an accessible loading state while session verification is pending.
 * - Redirects unauthenticated visitors to /login, preserving the target path only in memory.
 */
export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { status, isAuthenticated, setPostLoginRedirect } = useAuth();
  const navigate = useNavigate();
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  React.useEffect(() => {
    if (status === "unauthenticated") {
      setPostLoginRedirect(pathname);
      void navigate({ to: "/login", replace: true });
    }
  }, [navigate, pathname, setPostLoginRedirect, status]);

  if (status === "checking") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas px-4">
        <div className="w-full max-w-md">
          <LoadingState label="Verificando sesión activa..." rows={3} />
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  return <>{children}</>;
}
