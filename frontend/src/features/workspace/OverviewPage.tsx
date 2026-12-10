import { Link } from "@tanstack/react-router";
import {
  ArrowRight,
  CheckCircle2,
  FilePlus2,
  FileStack,
  Lock,
  Shield,
  UserCheck,
} from "lucide-react";
import {
  MetricsOverviewChart,
  PageHeader,
  StatusBadge,
  type DistributionDatum,
} from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { getNavigationForRole } from "@/config/navigation";
import { useAuth } from "@/features/identity/auth-context";
import { MOCK_PROCEDURES } from "@/fixtures/mock-contracts";
import { HUMAN_ROLE_LABELS, PUBLIC_STATES } from "@/types/contracts";

const SYNTHETIC_CHART_DATA: DistributionDatum[] = [
  { label: "Borrador", count: 1, fill: "#64748b" },
  { label: "Proc. IA", count: 1, fill: "#4f46e5" },
  { label: "Evaluación", count: 1, fill: "#d97706" },
  { label: "Observado", count: 1, fill: "#ea580c" },
  { label: "Error RPA", count: 1, fill: "#dc2626" },
  { label: "Registrado", count: 1, fill: "#059669" },
];

export function OverviewPage() {
  const { actor } = useAuth();
  if (!actor) {
    return null;
  }

  const role = actor.role;
  const visibleNav = getNavigationForRole(role).filter((item) => item.to !== "/");

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Espacio de trabajo"
        title={`Bienvenido, ${actor.displayName}`}
        description={`Has iniciado sesión con el rol ${HUMAN_ROLE_LABELS[role]}. Desde aquí puedes acceder a los módulos autorizados para tu perfil.`}
        badge={
          <Badge variant="success" className="gap-1">
            <UserCheck className="size-3" aria-hidden="true" />
            Sesión autenticada
          </Badge>
        }
        actions={
          <>
            <Button variant="outline" asChild>
              <Link to="/profile">
                <UserCheck className="size-4" aria-hidden="true" />
                Mi perfil
              </Link>
            </Button>
            {role === "SOLICITANTE" ? (
              <Button variant="secondary" asChild>
                <Link to="/expedients/new">
                  <FilePlus2 className="size-4" aria-hidden="true" />
                  Nueva solicitud
                </Link>
              </Button>
            ) : null}
            <Button asChild>
              <Link to="/expedients">
                <FileStack className="size-4" aria-hidden="true" />
                Ir a expedientes
              </Link>
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-xs font-medium uppercase tracking-wider">
              Rol autenticado
            </CardDescription>
            <CardTitle className="text-xl">{HUMAN_ROLE_LABELS[role]}</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            Cuenta verificada: <span className="font-medium text-ink">{actor.displayName}</span>.
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-xs font-medium uppercase tracking-wider">
              Módulos habilitados
            </CardDescription>
            <CardTitle className="text-xl tabular-nums">{visibleNav.length} secciones</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            Navegación adaptada a tu rol y verificada por el servidor en cada solicitud.
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-xs font-medium uppercase tracking-wider">
              Trámites contemplados
            </CardDescription>
            <CardTitle className="text-xl tabular-nums">
              {MOCK_PROCEDURES.length} tipos de trámite
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            Reembolsos y adquisiciones administrativas (vista de referencia).
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-xs font-medium uppercase tracking-wider">
              Estado de módulos
            </CardDescription>
            <CardTitle className="text-xl">Ingreso documental activo</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            Acceso, perfil, catálogo, expedientes y documentos conectados al servidor; evaluación y
            reportes en desarrollo.
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-6">
          <MetricsOverviewChart
            title="Vista de muestra de estados de expedientes (simulado)"
            description="Gráfico con datos de demostración en desarrollo. No refleja expedientes reales asociados a tu cuenta."
            data={SYNTHETIC_CHART_DATA}
            scopeLabel={role === "ADMINISTRADOR" ? "GLOBAL (MUESTRA)" : "ASIGNADOS (MUESTRA)"}
          />

          <Card>
            <CardHeader>
              <CardTitle>Estados del ciclo de vida de un expediente</CardTitle>
              <CardDescription>
                Referencia visual de los estados operativos utilizados en la plataforma.
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              {PUBLIC_STATES.map((state) => (
                <StatusBadge key={state} state={state} />
              ))}
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-5 space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Accesos disponibles para {HUMAN_ROLE_LABELS[role]}</CardTitle>
              <CardDescription>
                Módulos visibles según tu perfil actual. Los permisos definitivos siempre son
                validados por el servidor.
              </CardDescription>
            </CardHeader>
            <CardContent className="divide-y divide-hairline-subtle">
              {visibleNav.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.id}
                    to={item.to}
                    className="group flex items-start justify-between gap-3 py-3 first:pt-0 last:pb-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-sm"
                  >
                    <div className="flex items-start gap-3 min-w-0">
                      <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-md border border-hairline bg-surface-subtle text-brand-700 group-hover:bg-brand-50">
                        <Icon className="size-4" aria-hidden="true" />
                      </span>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-semibold text-ink group-hover:text-brand-700">
                            {item.label}
                          </span>
                          {item.isSimulatedFeature ? (
                            <Badge variant="mock" className="text-[10px]">
                              En desarrollo
                            </Badge>
                          ) : (
                            <Badge variant="success" className="text-[10px]">
                              Activo
                            </Badge>
                          )}
                        </div>
                        <p className="mt-0.5 text-xs text-ink-muted line-clamp-2">
                          {item.description}
                        </p>
                      </div>
                    </div>
                    <ArrowRight
                      className="mt-1 size-4 shrink-0 text-ink-muted transition-transform group-hover:translate-x-0.5 group-hover:text-brand-700"
                      aria-hidden="true"
                    />
                  </Link>
                );
              })}
            </CardContent>
          </Card>

          <Alert variant="info">
            <Shield className="size-4" aria-hidden="true" />
            <AlertTitle>Seguridad de tu sesión</AlertTitle>
            <AlertDescription className="space-y-1.5 text-xs">
              <p className="flex items-center gap-1.5">
                <Lock className="size-3.5 shrink-0" aria-hidden="true" />
                Tu sesión tiene una vigencia máxima de 15 minutos y se conserva únicamente en esta
                pestaña.
              </p>
              <p className="flex items-center gap-1.5">
                <CheckCircle2 className="size-3.5 shrink-0" aria-hidden="true" />
                Al cerrar sesión se eliminan tu credencial activa y los datos en caché del
                navegador.
              </p>
            </AlertDescription>
          </Alert>
        </div>
      </div>

      <Separator />
      <p className="text-xs text-ink-muted">
        <strong>DocuFlow AI</strong> · Autenticación, perfil, catálogo de trámites, expedientes y
        gestión documental conectados al servidor. Los módulos marcados como en desarrollo utilizan
        temporalmente datos de muestra.
      </p>
    </div>
  );
}
