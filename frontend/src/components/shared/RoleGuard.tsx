import * as React from "react";
import { ShieldAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useSimulatedSession } from "@/providers/SimulatedSessionContext";
import { HUMAN_ROLE_LABELS, type HumanRole } from "@/types/contracts";

export interface RoleGuardProps {
  allowedRoles: readonly HumanRole[];
  resourceLabel: string;
  children: React.ReactNode;
}

/**
 * Visual RBAC guard reflecting docs/domain/authorization-matrix.md.
 * Explicitly states that backend authorization is always authoritative (RN-003 / D03).
 */
export function RoleGuard({ allowedRoles, resourceLabel, children }: RoleGuardProps) {
  const { role, switchRole } = useSimulatedSession();

  if (allowedRoles.includes(role)) {
    return <>{children}</>;
  }

  const suggestedRole = allowedRoles[0];

  return (
    <Card className="border-amber-300 bg-amber-50/50" role="alert">
      <CardHeader>
        <div className="flex items-center gap-2.5">
          <span className="flex size-9 items-center justify-center rounded-md border border-amber-300 bg-amber-100 text-amber-900">
            <ShieldAlert className="size-4" aria-hidden="true" />
          </span>
          <div>
            <CardTitle className="text-amber-950">
              Acceso no permitido para el rol simulado ({HUMAN_ROLE_LABELS[role]})
            </CardTitle>
            <CardDescription className="text-amber-900/90">
              HTTP 403 simulado · Matriz de autorización v1.0.0 — {resourceLabel}
            </CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-amber-950/90 leading-relaxed">
          Esta vista está restringida a los roles{" "}
          <strong>{allowedRoles.map((r) => HUMAN_ROLE_LABELS[r]).join(" / ")}</strong> según{" "}
          <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs">
            docs/domain/authorization-matrix.md
          </code>
          . Este control visual de interfaz nunca sustituye la verificación autoritativa del backend
          FastAPI en cada solicitud.
        </p>
        {suggestedRole ? (
          <div className="flex flex-wrap items-center gap-2">
            <Button size="sm" onClick={() => switchRole(suggestedRole)}>
              Cambiar simulación a {HUMAN_ROLE_LABELS[suggestedRole]}
            </Button>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
