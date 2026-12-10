import {
  MetricsOverviewChart,
  PageHeader,
  RoleGuard,
  type DistributionDatum,
} from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { MOCK_DASHBOARD_SUMMARY } from "@/fixtures/mock-contracts";
import { useAuth } from "@/features/identity/auth-context";

export function DashboardPage() {
  const { actor } = useAuth();
  const role = actor?.role;
  const scope = role === "ADMINISTRADOR" ? "GLOBAL" : "ASSIGNED";
  const summary = MOCK_DASHBOARD_SUMMARY[scope];

  const chartData: DistributionDatum[] = [
    { label: "Pendientes", count: summary.pending, fill: "#0f3d5e" },
    { label: "Observados", count: summary.observed, fill: "#ea580c" },
    { label: "Registrados", count: summary.registered, fill: "#059669" },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="MOD-10 · Placeholder IMP-028"
        title="Dashboard operativo"
        description="Contrato GET /api/v1/dashboard/summary con aislamiento de alcance: ASSIGNED para Evaluador y GLOBAL para Administrador. Prohibido para Solicitante."
        badge={<Badge variant="mock">DATOS SINTÉTICOS · IMP-028</Badge>}
      />

      <RoleGuard
        allowedRoles={["EVALUADOR", "ADMINISTRADOR"]}
        resourceLabel="Dashboard operativo (/dashboard)"
      >
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "Total (mock)", value: summary.total, note: `scope=${summary.scope}` },
            {
              label: "Pendientes (mock)",
              value: summary.pending,
              note: "Borrador / IA / Evaluación / RPA",
            },
            {
              label: "Observados (mock)",
              value: summary.observed,
              note: "En espera de subsanación",
            },
            {
              label: "Registrados (mock)",
              value: summary.registered,
              note: "Confirmación real de portal",
            },
          ].map((item) => (
            <Card key={item.label}>
              <CardHeader className="pb-2">
                <CardDescription className="font-mono text-[11px] uppercase tracking-wider">
                  {item.label}
                </CardDescription>
                <CardTitle className="font-mono text-2xl tabular-nums">{item.value}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-ink-muted">{item.note}</CardContent>
            </Card>
          ))}
        </div>

        <MetricsOverviewChart
          title={`Resumen agregado sintético (${summary.scope})`}
          description="Cifras estrictamente sintéticas de demostración. No representan resultados experimentales D11 ni métricas reales del proyecto."
          data={chartData}
          scopeLabel={summary.scope}
        />
      </RoleGuard>
    </div>
  );
}
