import * as React from "react";
import { Link } from "@tanstack/react-router";
import { ArrowLeft, ShieldAlert, UserCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/features/identity/auth-context";
import { HUMAN_ROLE_LABELS, type HumanRole } from "@/types/contracts";

export interface RoleGuardProps {
  allowedRoles: readonly HumanRole[];
  resourceLabel: string;
  children: React.ReactNode;
}

/**
 * Visual RBAC guard aligned with docs/domain/authorization-matrix.md.
 * Server-side authorization in FastAPI always remains authoritative on every request.
 */
export function RoleGuard({ allowedRoles, resourceLabel, children }: RoleGuardProps) {
  const { actor } = useAuth();

  if (!actor) {
    return null;
  }

  if (allowedRoles.includes(actor.role)) {
    return <>{children}</>;
  }

  return (
    <Card className="border-amber-300 bg-amber-50/50" role="alert">
      <CardHeader>
        <div className="flex items-center gap-2.5">
          <span className="flex size-9 items-center justify-center rounded-md border border-amber-300 bg-amber-100 text-amber-900">
            <ShieldAlert className="size-4" aria-hidden="true" />
          </span>
          <div>
            <CardTitle className="text-amber-950">
              Acceso no autorizado para tu rol ({HUMAN_ROLE_LABELS[actor.role]})
            </CardTitle>
            <CardDescription className="text-amber-900/90">
              Permiso insuficiente — {resourceLabel}
            </CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-amber-950/90 leading-relaxed">
          Esta sección está habilitada únicamente para los roles{" "}
          <strong>{allowedRoles.map((r) => HUMAN_ROLE_LABELS[r]).join(" o ")}</strong>. El control
          de acceso mostrado en pantalla complementa la verificación obligatoria que aplica el
          servidor en cada solicitud.
        </p>
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" asChild>
            <Link to="/">
              <ArrowLeft className="size-4" aria-hidden="true" />
              Volver al inicio
            </Link>
          </Button>
          <Button size="sm" variant="outline" asChild>
            <Link to="/profile">
              <UserCheck className="size-4" aria-hidden="true" />
              Ver mi perfil
            </Link>
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
