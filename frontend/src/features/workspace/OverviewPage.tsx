import { Link } from "@tanstack/react-router";
import { ArrowRight, CheckCircle2, FileStack, Lock, Palette, Shield } from "lucide-react";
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
import { MOCK_EXPEDIENTS, MOCK_PROCEDURES } from "@/fixtures/mock-contracts";
import { useSimulatedSession } from "@/providers/SimulatedSessionContext";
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
  const { actor, role } = useSimulatedSession();
  const visibleNav = getNavigationForRole(role).filter((item) => item.to !== "/");

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="PH-01 · IMP-006 · Fundación Frontend"
        title="Espacio operativo de DocuFlow AI"
        description="Aplicación base ejecutable con Design System, navegación adaptable por rol contractual (D03/D04) y cliente HTTP tipado sobre OpenAPI v1.0.0."
        badge={<Badge variant="mock">MODO MOCK / DESARROLLO</Badge>}
        actions={
          <>
            <Button variant="outline" asChild>
              <Link to="/design-system">
                <Palette className="size-4" aria-hidden="true" />
                Design System
              </Link>
            </Button>
            <Button asChild>
              <Link to="/expedients">
                <FileStack className="size-4" aria-hidden="true" />
                Explorar expedientes
              </Link>
            </Button>
          </>
        }
      />

      {/* Key Architectural Summary Strip (not generic fake KPIs) */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="font-mono text-[11px] uppercase tracking-wider">
              Rol simulado activo
            </CardDescription>
            <CardTitle className="text-xl">{HUMAN_ROLE_LABELS[role]}</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            Actor: <span className="font-medium text-ink">{actor.displayName}</span> · Matriz RBAC
            v1.0.0.
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="font-mono text-[11px] uppercase tracking-wider">
              Contrato congelado
            </CardDescription>
            <CardTitle className="text-xl font-mono tabular-nums">OpenAPI v1.0.0</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            31 operaciones totales · <span className="font-mono">E02–E09</span> activas ·{" "}
            <span className="font-mono">E01</span> diferida.
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="font-mono text-[11px] uppercase tracking-wider">
              Catálogo normativo
            </CardDescription>
            <CardTitle className="text-xl tabular-nums">
              {MOCK_PROCEDURES.length} trámites
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            DF-01 Reembolso (3 docs) y DF-02 Adquisición (2 docs).
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="font-mono text-[11px] uppercase tracking-wider">
              Fixtures sintéticos
            </CardDescription>
            <CardTitle className="text-xl tabular-nums">
              {MOCK_EXPEDIENTS.length} expedientes mock
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-ink-secondary">
            Cero PII real · Sin llamadas a FastAPI, Gemini, Resend ni UiPath.
          </CardContent>
        </Card>
      </div>

      {/* Main Asymmetric Split */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-6">
          <MetricsOverviewChart
            title="Distribución de fixtures sintéticos por estado"
            description="Componente Recharts inicializado para validación visual (IMP-006). Los agregados reales se integrarán en IMP-028."
            data={SYNTHETIC_CHART_DATA}
            scopeLabel={role === "ADMINISTRADOR" ? "GLOBAL" : "ASSIGNED"}
          />

          <Card>
            <CardHeader>
              <CardTitle>Máquina de estados pública aprobada (11 estados)</CardTitle>
              <CardDescription>
                Etiquetas oficiales de <code className="font-mono text-xs">state-machine.md</code>{" "}
                con ícono semántico + contraste accesible (nunca dependiente solo del color).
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
              <CardTitle>Módulos visibles para {HUMAN_ROLE_LABELS[role]}</CardTitle>
              <CardDescription>
                Rutas preparadas en TanStack Router conforme a{" "}
                <code className="font-mono text-xs">authorization-matrix.md</code>.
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
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-ink group-hover:text-brand-700">
                            {item.label}
                          </span>
                          <Badge variant="secondary" className="font-mono text-[10px]">
                            {item.targetUnit}
                          </Badge>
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
            <AlertTitle>Reglas de seguridad y sesión vigentes (D03 / D16)</AlertTitle>
            <AlertDescription className="space-y-1.5 text-xs">
              <p className="flex items-center gap-1.5">
                <Lock className="size-3.5 shrink-0" aria-hidden="true" />
                JWT humano en memoria (15 min, sin refresh, nunca en localStorage).
              </p>
              <p className="flex items-center gap-1.5">
                <CheckCircle2 className="size-3.5 shrink-0" aria-hidden="true" />
                Solo configuración pública (<code className="font-mono">API_PUBLIC_BASE_URL</code>),
                cero secretos <code className="font-mono">VITE_*</code>.
              </p>
            </AlertDescription>
          </Alert>
        </div>
      </div>

      <Separator />
      <p className="text-xs text-ink-muted">
        Identidad tipográfica provisional <strong>DocuFlow AI</strong> · Fundación PH-01 (IMP-006).
        Las unidades funcionales posteriores se integrarán progresivamente contra el backend FastAPI
        sin alterar el contrato congelado v1.0.0.
      </p>
    </div>
  );
}
