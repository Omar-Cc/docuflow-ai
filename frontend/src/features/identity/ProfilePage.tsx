import * as React from "react";
import { useNavigate } from "@tanstack/react-router";
import { CheckCircle2, Clock, LogOut, RefreshCw, ShieldCheck, UserCheck } from "lucide-react";
import { PageHeader } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { formatLimaDateTime } from "@/lib/formatters";
import { HUMAN_ROLE_LABELS, type HumanRole } from "@/types/contracts";
import { getSessionRefreshErrorMessage } from "./auth-errors";
import { useAuth } from "./auth-context";

const ROLE_CAPABILITIES: Record<HumanRole, readonly string[]> = {
  SOLICITANTE: [
    "Crear y consultar únicamente tus propios expedientes de trámites.",
    "Adjuntar, sustituir y presentar documentos en expedientes propios en borrador u observados.",
    "Consultar el estado, historial y notificaciones visibles de tus expedientes.",
  ],
  EVALUADOR: [
    "Consultar, revisar y decidir únicamente sobre los expedientes asignados a tu cuenta.",
    "Corregir extracciones durante la etapa de evaluación y registrar decisiones fundadas.",
    "Consultar el resumen agregado del dashboard correspondiente a tus expedientes asignados.",
  ],
  ADMINISTRADOR: [
    "Gestionar la cola operativa de expedientes sin asignar y realizar asignaciones o reasignaciones.",
    "Supervisar automatizaciones, notificaciones, usuarios y auditoría general del sistema.",
    "Consultar el dashboard global y evaluar expedientes que estén asignados a tu cuenta.",
  ],
};

function formatRemainingMinutes(expiresAtMs: number | null, nowMs: number): string {
  if (expiresAtMs === null) {
    return "Sin vigencia activa";
  }
  const remainingSeconds = Math.max(0, Math.floor((expiresAtMs - nowMs) / 1000));
  const minutes = Math.floor(remainingSeconds / 60);
  const seconds = remainingSeconds % 60;
  return `${minutes} min ${seconds.toString().padStart(2, "0")} s`;
}

export function ProfilePage() {
  const navigate = useNavigate();
  const { actor, expiresAtMs, refreshSession, logout } = useAuth();

  const [isRefreshing, setIsRefreshing] = React.useState(false);
  const [feedback, setFeedback] = React.useState<{
    kind: "success" | "error";
    message: string;
  } | null>(null);
  const [nowMs, setNowMs] = React.useState(() => Date.now());

  React.useEffect(() => {
    const intervalId = window.setInterval(() => {
      setNowMs(Date.now());
    }, 1000);
    return () => {
      window.clearInterval(intervalId);
    };
  }, []);

  if (!actor) {
    return null;
  }

  const handleRefresh = async () => {
    setIsRefreshing(true);
    setFeedback(null);
    try {
      const updated = await refreshSession();
      if (updated) {
        setFeedback({
          kind: "success",
          message: "Identidad y permisos vigentes confirmados con el servidor.",
        });
      }
    } catch (error) {
      setFeedback({
        kind: "error",
        message: getSessionRefreshErrorMessage(error),
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleLogout = () => {
    logout();
    void navigate({ to: "/login", replace: true });
  };

  const expiresAtIso = expiresAtMs ? new Date(expiresAtMs).toISOString() : null;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Identidad y acceso"
        title="Mi perfil"
        description="Información de lectura de tu cuenta autenticada y estado actual de tu sesión."
        badge={
          <Badge variant="success" className="gap-1">
            <UserCheck className="size-3" aria-hidden="true" />
            Sesión verificada
          </Badge>
        }
        actions={
          <>
            <Button variant="outline" onClick={handleRefresh} disabled={isRefreshing}>
              <RefreshCw
                className={isRefreshing ? "size-4 animate-spin" : "size-4"}
                aria-hidden="true"
              />
              {isRefreshing ? "Verificando..." : "Verificar sesión"}
            </Button>
            <Button variant="destructive" onClick={handleLogout}>
              <LogOut className="size-4" aria-hidden="true" />
              Cerrar sesión
            </Button>
          </>
        }
      />

      {feedback ? (
        <Alert variant={feedback.kind === "success" ? "success" : "destructive"}>
          <CheckCircle2 className="size-4" aria-hidden="true" />
          <AlertTitle>
            {feedback.kind === "success" ? "Sesión verificada" : "No se pudo verificar la sesión"}
          </AlertTitle>
          <AlertDescription>{feedback.message}</AlertDescription>
        </Alert>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="size-4 text-brand-700" aria-hidden="true" />
              Datos de identidad
            </CardTitle>
            <CardDescription>
              Perfil de solo lectura obtenido directamente desde el servicio de autenticación.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <dl className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-md border border-hairline bg-surface-subtle p-3.5">
                <dt className="text-xs font-medium uppercase tracking-wider text-ink-muted">
                  Nombre visible
                </dt>
                <dd className="mt-1 text-base font-semibold text-ink">{actor.displayName}</dd>
              </div>

              <div className="rounded-md border border-hairline bg-surface-subtle p-3.5">
                <dt className="text-xs font-medium uppercase tracking-wider text-ink-muted">
                  Rol asignado
                </dt>
                <dd className="mt-1 flex items-center gap-2">
                  <Badge variant="outline" className="text-xs font-semibold">
                    {HUMAN_ROLE_LABELS[actor.role]}
                  </Badge>
                </dd>
              </div>

              <div className="rounded-md border border-hairline bg-surface-subtle p-3.5 sm:col-span-2">
                <dt className="text-xs font-medium uppercase tracking-wider text-ink-muted">
                  Identificador de cuenta
                </dt>
                <dd className="mt-1 font-mono text-xs text-ink-secondary break-all">{actor.id}</dd>
              </div>
            </dl>

            <Separator />

            <div className="space-y-2">
              <h2 className="text-sm font-semibold text-ink">
                Alcance operativo para {HUMAN_ROLE_LABELS[actor.role]}
              </h2>
              <ul className="list-disc space-y-1.5 pl-5 text-sm text-ink-secondary">
                {ROLE_CAPABILITIES[actor.role].map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <p className="pt-1 text-xs text-ink-muted">
                Todos los permisos y restricciones por expediente son verificados por el servidor en
                cada solicitud.
              </p>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Clock className="size-4 text-brand-700" aria-hidden="true" />
              Estado de la sesión
            </CardTitle>
            <CardDescription>
              Vigencia local de tu sesión actual en esta pestaña del navegador.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-sm text-ink-secondary">
            <dl className="space-y-3 rounded-md border border-hairline bg-surface-subtle p-3.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <dt className="text-ink-muted">Duración máxima</dt>
                <dd className="font-mono font-medium text-ink">15 minutos</dd>
              </div>
              <div className="flex items-center justify-between gap-2">
                <dt className="text-ink-muted">Tiempo restante estimado</dt>
                <dd className="font-mono font-medium text-ink tabular-nums">
                  {formatRemainingMinutes(expiresAtMs, nowMs)}
                </dd>
              </div>
              {expiresAtIso ? (
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-ink-muted">Vencimiento estimado</dt>
                  <dd className="font-mono text-ink tabular-nums">
                    {formatLimaDateTime(expiresAtIso)}
                  </dd>
                </div>
              ) : null}
              <div className="flex items-center justify-between gap-2">
                <dt className="text-ink-muted">Almacenamiento de credenciales</dt>
                <dd className="font-medium text-ink">Solo en memoria temporal</dd>
              </div>
            </dl>

            <p className="text-xs leading-relaxed text-ink-secondary">
              Tu sesión no se guarda en almacenamiento persistente del navegador. Al cerrar sesión,
              se elimina inmediatamente la credencial en memoria y se limpia la caché local de datos
              de esta pestaña.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
