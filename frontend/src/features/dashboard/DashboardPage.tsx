import * as React from "react";
import { useNavigate } from "@tanstack/react-router";
import { RefreshCw } from "lucide-react";
import {
  DataTable,
  EmptyState,
  ErrorState,
  LoadingState,
  MetricsOverviewChart,
  PageHeader,
  RoleGuard,
  StatusBadge,
  type DataTableColumn,
  type DistributionDatum,
} from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useDashboardSummaryQuery } from "@/features/admin/hooks";
import { useAuth } from "@/features/identity/auth-context";
import { useExpedientsListQuery } from "@/features/intake";
import { formatLimaDateTime } from "@/lib/formatters";
import {
  HUMAN_ROLE_LABELS,
  PROCEDURE_CODES,
  type Expedient,
  type ProcedureCode,
  type PublicState,
} from "@/types/contracts";

type PeriodFilter = "ALL" | "7D" | "30D" | "THIS_MONTH";

const PERIOD_LABELS: Record<PeriodFilter, string> = {
  ALL: "Todo el periodo disponible",
  "7D": "Últimos 7 días",
  "30D": "Últimos 30 días",
  THIS_MONTH: "Mes actual",
};

const AUTOMATION_STATES = new Set<PublicState>([
  "PENDIENTE_REGISTRO",
  "REGISTRO_EN_PROCESO",
  "ERROR_RPA",
  "REGISTRADO",
]);

function matchesPeriod(isoDate: string, period: PeriodFilter): boolean {
  if (period === "ALL") {
    return true;
  }
  const timestamp = Date.parse(isoDate);
  if (Number.isNaN(timestamp)) {
    return false;
  }
  const now = new Date();
  if (period === "7D") {
    return now.getTime() - timestamp <= 7 * 24 * 60 * 60 * 1000;
  }
  if (period === "30D") {
    return now.getTime() - timestamp <= 30 * 24 * 60 * 60 * 1000;
  }
  const parsed = new Date(timestamp);
  return (
    parsed.getUTCFullYear() === now.getUTCFullYear() && parsed.getUTCMonth() === now.getUTCMonth()
  );
}

export function DashboardPage() {
  const navigate = useNavigate();
  const { actor } = useAuth();
  const role = actor?.role;
  const isAllowed = role === "EVALUADOR" || role === "ADMINISTRADOR";

  const [procedureFilter, setProcedureFilter] = React.useState<ProcedureCode | "ALL">("ALL");
  const [periodFilter, setPeriodFilter] = React.useState<PeriodFilter>("ALL");

  const summaryQuery = useDashboardSummaryQuery(
    procedureFilter === "ALL" ? undefined : procedureFilter,
    isAllowed,
  );

  const expedientsQuery = useExpedientsListQuery(
    {
      limit: 100,
      ...(procedureFilter !== "ALL" ? { procedureCode: procedureFilter } : {}),
    },
    isAllowed,
  );

  const summary = summaryQuery.data ?? null;
  const loadedExpedients = React.useMemo(
    () => expedientsQuery.data?.items ?? [],
    [expedientsQuery.data?.items],
  );

  const periodFilteredExpedients = React.useMemo(
    () => loadedExpedients.filter((item) => matchesPeriod(item.updatedAt, periodFilter)),
    [loadedExpedients, periodFilter],
  );

  const administrativeCount = React.useMemo(
    () => periodFilteredExpedients.filter((e) => !AUTOMATION_STATES.has(e.state)).length,
    [periodFilteredExpedients],
  );
  const automationCount = React.useMemo(
    () => periodFilteredExpedients.filter((e) => AUTOMATION_STATES.has(e.state)).length,
    [periodFilteredExpedients],
  );

  const chartData: DistributionDatum[] = React.useMemo(() => {
    if (!summary) return [];
    const others = Math.max(
      0,
      summary.total - (summary.pending + summary.observed + summary.registered),
    );
    const base: DistributionDatum[] = [
      { label: "Pendientes", count: summary.pending, fill: "#0f3d5e" },
      { label: "Observados", count: summary.observed, fill: "#ea580c" },
      { label: "Registrados", count: summary.registered, fill: "#059669" },
    ];
    if (others > 0) {
      base.push({ label: "Rechazados / Otros", count: others, fill: "#64748b" });
    }
    return base;
  }, [summary]);

  const recentColumns: DataTableColumn<Expedient>[] = [
    {
      id: "code",
      header: "Expediente",
      cell: (row) => <span className="font-mono font-semibold text-brand-800">{row.code}</span>,
    },
    {
      id: "procedure",
      header: "Trámite",
      cell: (row) => (
        <Badge variant="outline" className="font-mono">
          {row.procedureCode}
        </Badge>
      ),
    },
    {
      id: "category",
      header: "Etapa",
      cell: (row) =>
        AUTOMATION_STATES.has(row.state) ? (
          <Badge variant="default">Automatización RPA</Badge>
        ) : (
          <Badge variant="secondary">Gestión administrativa</Badge>
        ),
    },
    {
      id: "state",
      header: "Estado",
      cell: (row) => <StatusBadge state={row.state} />,
    },
    {
      id: "updatedAt",
      header: "Última actualización (Lima)",
      cell: (row) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(row.updatedAt)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Indicadores operativos"
        title="Dashboard operativo"
        description={
          role
            ? `Métricas agregadas reales consultadas al servidor bajo tu perfil ${HUMAN_ROLE_LABELS[role]} (ASSIGNED para Evaluador, GLOBAL para Administrador).`
            : "Métricas agregadas reales consultadas al servidor."
        }
        badge={
          summary ? (
            <Badge variant="secondary" className="font-mono text-[11px]">
              Alcance: {summary.scope}
            </Badge>
          ) : undefined
        }
        actions={
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={summaryQuery.isFetching || expedientsQuery.isFetching}
            onClick={() => {
              void summaryQuery.refetch();
              void expedientsQuery.refetch();
            }}
          >
            <RefreshCw
              className={`size-3.5 ${summaryQuery.isFetching ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Actualizar indicadores
          </Button>
        }
      />

      <RoleGuard
        allowedRoles={["EVALUADOR", "ADMINISTRADOR"]}
        resourceLabel="Dashboard operativo (/dashboard)"
      >
        <div className="space-y-6">
          {/* Filters */}
          <Card>
            <CardContent className="pt-5 flex flex-wrap items-center gap-3">
              <div className="w-56">
                <Select
                  value={procedureFilter}
                  onValueChange={(v) => setProcedureFilter(v as ProcedureCode | "ALL")}
                >
                  <SelectTrigger aria-label="Filtrar indicadores por tipo de trámite">
                    <SelectValue placeholder="Tipo de trámite" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="ALL">Todos los trámites (DF-01 y DF-02)</SelectItem>
                    {PROCEDURE_CODES.map((code) => (
                      <SelectItem key={code} value={code}>
                        {code === "DF-01" ? "DF-01 — Reembolsos" : "DF-02 — Adquisiciones"}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="w-56">
                <Select
                  value={periodFilter}
                  onValueChange={(v) => setPeriodFilter(v as PeriodFilter)}
                >
                  <SelectTrigger aria-label="Filtrar tabla operativa por periodo">
                    <SelectValue placeholder="Periodo" />
                  </SelectTrigger>
                  <SelectContent>
                    {(Object.keys(PERIOD_LABELS) as PeriodFilter[]).map((key) => (
                      <SelectItem key={key} value={key}>
                        {PERIOD_LABELS[key]}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {role ? (
                <Badge variant="outline" className="ml-auto font-mono text-xs">
                  Rol: {HUMAN_ROLE_LABELS[role]} ({role === "ADMINISTRADOR" ? "GLOBAL" : "ASSIGNED"}
                  )
                </Badge>
              ) : null}
            </CardContent>
          </Card>

          {/* Server Aggregated KPIs */}
          {summaryQuery.isLoading ? (
            <LoadingState label="Consultando indicadores agregados reales..." />
          ) : summaryQuery.isError ? (
            <ErrorState
              title="No se pudieron cargar los indicadores del servidor"
              error={summaryQuery.error}
              onRetry={() => void summaryQuery.refetch()}
            />
          ) : summary ? (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  {
                    label: "Total expedientes",
                    value: summary.total,
                    note: `Alcance del servidor: ${summary.scope}`,
                  },
                  {
                    label: "Pendientes",
                    value: summary.pending,
                    note: "En trámite, IA, evaluación o cola RPA",
                  },
                  {
                    label: "Observados",
                    value: summary.observed,
                    note: "En espera de subsanación del solicitante",
                  },
                  {
                    label: "Registrados",
                    value: summary.registered,
                    note: "Confirmación oficial en portal legacy",
                  },
                ].map((item) => (
                  <Card key={item.label}>
                    <CardHeader className="pb-2">
                      <CardDescription className="font-mono text-[11px] uppercase tracking-wider">
                        {item.label}
                      </CardDescription>
                      <CardTitle className="font-mono text-2xl tabular-nums">
                        {item.value}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="text-xs text-ink-muted">{item.note}</CardContent>
                  </Card>
                ))}
              </div>

              {summary.total === 0 ? (
                <EmptyState
                  title="Aún no hay expedientes en este alcance"
                  description="Los gráficos e indicadores se poblarán automáticamente a medida que se registren y procesen expedientes reales."
                />
              ) : (
                <MetricsOverviewChart
                  title={`Resumen agregado real (${summary.scope})`}
                  description={
                    procedureFilter === "ALL"
                      ? "Recuentos reales devueltos por GET /api/v1/dashboard/summary."
                      : `Recuentos reales filtrados para ${procedureFilter}.`
                  }
                  data={chartData}
                  scopeLabel={summary.scope}
                />
              )}
            </>
          ) : null}

          {/* Period & Administrative vs Automation Separation */}
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle className="text-base">
                    Desglose operativo por etapa y periodo ({PERIOD_LABELS[periodFilter]})
                  </CardTitle>
                  <CardDescription>
                    Separación explícita entre estados administrativos y estados de automatización
                    RPA sobre expedientes reales consultados.
                  </CardDescription>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="secondary">Administrativos: {administrativeCount}</Badge>
                  <Badge variant="default">Automatización RPA: {automationCount}</Badge>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {expedientsQuery.data?.nextCursor ? (
                <p className="text-xs text-ink-muted">
                  Nota: El filtro por periodo aplica sobre los {loadedExpedients.length} expedientes
                  más recientes recuperados en esta página.
                </p>
              ) : null}

              <DataTable
                columns={recentColumns}
                data={periodFilteredExpedients}
                getRowKey={(row) => row.id}
                isLoading={expedientsQuery.isLoading}
                error={expedientsQuery.error}
                onRetry={() => void expedientsQuery.refetch()}
                emptyTitle={
                  role === "ADMINISTRADOR" && summary && summary.total > 0
                    ? "Sin expedientes asignados directamente a tu cuenta"
                    : "Sin expedientes en el periodo seleccionado"
                }
                emptyDescription={
                  role === "ADMINISTRADOR" && summary && summary.total > 0
                    ? "Los indicadores superiores reflejan el total global de la plataforma. Por política de visibilidad, esta tabla muestra únicamente expedientes asignados a tu usuario."
                    : "No existen expedientes reales dentro de tu alcance para el filtro de trámite y periodo aplicado."
                }
                onRowClick={(row) => {
                  void navigate({
                    to: "/expedients/$expedientId",
                    params: { expedientId: row.id },
                  });
                }}
              />
            </CardContent>
          </Card>
        </div>
      </RoleGuard>
    </div>
  );
}
