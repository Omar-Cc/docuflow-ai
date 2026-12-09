import * as React from "react";
import { useNavigate } from "@tanstack/react-router";
import { Eye, Filter, PlusCircle, RotateCcw, Search } from "lucide-react";
import { ApiError } from "@/api/errors";
import {
  ConfirmActionDialog,
  DataTable,
  ErrorState,
  PageHeader,
  StatusBadge,
  type DataTableColumn,
} from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { MOCK_EXPEDIENTS } from "@/fixtures/mock-contracts";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import { useSimulatedSession } from "@/providers/SimulatedSessionContext";
import {
  HUMAN_ROLE_LABELS,
  PROCEDURE_CODES,
  PUBLIC_STATES,
  PUBLIC_STATE_LABELS,
  type Expedient,
  type ProcedureCode,
  type PublicState,
} from "@/types/contracts";

type SimulatedUiMode = "data" | "loading" | "empty" | "error503" | "error412" | "error403";

export function ExpedientsPage() {
  const navigate = useNavigate();
  const { role } = useSimulatedSession();

  const [queryText, setQueryText] = React.useState("");
  const [procedureFilter, setProcedureFilter] = React.useState<ProcedureCode | "ALL">("ALL");
  const [stateFilter, setStateFilter] = React.useState<PublicState | "ALL">("ALL");
  const [uiMode, setUiMode] = React.useState<SimulatedUiMode>("data");
  const [confirmOpen, setConfirmOpen] = React.useState(false);
  const [lastFeedback, setLastFeedback] = React.useState<string | null>(null);

  const filteredData = React.useMemo(() => {
    if (uiMode === "empty") {
      return [];
    }
    return MOCK_EXPEDIENTS.filter((item) => {
      if (procedureFilter !== "ALL" && item.procedureCode !== procedureFilter) {
        return false;
      }
      if (stateFilter !== "ALL" && item.state !== stateFilter) {
        return false;
      }
      if (queryText.trim() !== "") {
        const needle = queryText.trim().toLowerCase();
        return item.code.toLowerCase().includes(needle);
      }
      return true;
    });
  }, [procedureFilter, queryText, stateFilter, uiMode]);

  const simulatedError = React.useMemo(() => {
    if (uiMode === "error503") {
      return new ApiError({
        status: 503,
        code: "SERVICE_UNAVAILABLE",
        message: "Simulación: el servicio FastAPI no está disponible temporalmente.",
        correlationId: "00000000-0000-4000-8000-000000009503",
      });
    }
    if (uiMode === "error412") {
      return new ApiError({
        status: 412,
        code: "PRECONDITION_FAILED",
        message: 'Simulación: el expediente cambió en servidor (If-Match "v1" obsoleto).',
        correlationId: "00000000-0000-4000-8000-000000009412",
      });
    }
    if (uiMode === "error403") {
      return new ApiError({
        status: 403,
        code: "FORBIDDEN_SCOPE",
        message: "Simulación: operación no autorizada para el actor o alcance vigente.",
        correlationId: "00000000-0000-4000-8000-000000009403",
      });
    }
    return undefined;
  }, [uiMode]);

  const columns: DataTableColumn<Expedient>[] = [
    {
      id: "code",
      header: "Código",
      cell: (row) => (
        <div className="space-y-0.5">
          <span className="font-mono text-sm font-semibold text-brand-800">{row.code}</span>
          <span className="block font-mono text-[11px] text-ink-muted">
            ETag {buildStrongEtag(row.version)}
          </span>
        </div>
      ),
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
      id: "state",
      header: "Estado público",
      cell: (row) => <StatusBadge state={row.state} />,
    },
    {
      id: "assignment",
      header: "Asignación",
      cell: (row) =>
        row.assigneeId ? (
          <span className="font-mono text-xs text-ink-secondary">Asignado</span>
        ) : (
          <Badge variant="warning">Sin asignar (D04)</Badge>
        ),
    },
    {
      id: "updatedAt",
      header: "Actualizado (Lima)",
      cell: (row) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(row.updatedAt)}
        </span>
      ),
    },
    {
      id: "actions",
      header: "Acción",
      align: "right",
      cell: (row) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={(e) => {
            e.stopPropagation();
            void navigate({ to: "/expedients/$expedientId", params: { expedientId: row.id } });
          }}
        >
          <Eye className="size-3.5" aria-hidden="true" />
          Abrir detalle
        </Button>
      ),
    },
  ];

  const resetFilters = () => {
    setQueryText("");
    setProcedureFilter("ALL");
    setStateFilter("ALL");
    setUiMode("data");
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="MOD-02 / MOD-03 · Placeholder funcional IMP-012"
        title="Expedientes administrativos"
        description={`Vista de fundación para ${HUMAN_ROLE_LABELS[role]}. Representa GET /api/v1/expedients con filtros contractuales (procedureCode, state, q), cursor opaco y recuperación de borrador RF-005 vía E02 (E01 diferida).`}
        badge={<Badge variant="mock">FIXTURES MOCK</Badge>}
        actions={
          role === "SOLICITANTE" ? (
            <Button onClick={() => setConfirmOpen(true)}>
              <PlusCircle className="size-4" aria-hidden="true" />
              Simular creación de borrador
            </Button>
          ) : (
            <Button variant="outline" onClick={() => setConfirmOpen(true)}>
              Ver diálogo de confirmación
            </Button>
          )
        }
      />

      {lastFeedback ? (
        <div
          role="status"
          className="flex items-center justify-between rounded-md border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-950"
        >
          <span>{lastFeedback}</span>
          <Button variant="ghost" size="sm" onClick={() => setLastFeedback(null)}>
            Descartar
          </Button>
        </div>
      ) : null}

      {/* Filter & Simulated State Bar */}
      <Card>
        <CardContent className="pt-5 space-y-4">
          <div className="grid gap-3 md:grid-cols-12">
            <div className="md:col-span-5">
              <label htmlFor="expedient-search" className="sr-only">
                Buscar expediente por código público
              </label>
              <div className="relative">
                <Search
                  className="pointer-events-none absolute top-2.5 left-3 size-4 text-ink-muted"
                  aria-hidden="true"
                />
                <Input
                  id="expedient-search"
                  value={queryText}
                  onChange={(e) => setQueryText(e.target.value)}
                  placeholder="Buscar por código (ej. EXP-SINT-0002)..."
                  className="pl-9"
                />
              </div>
            </div>

            <div className="md:col-span-3">
              <Select
                value={procedureFilter}
                onValueChange={(v) => setProcedureFilter(v as ProcedureCode | "ALL")}
              >
                <SelectTrigger aria-label="Filtrar por tipo de trámite">
                  <SelectValue placeholder="Tipo de trámite" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="ALL">Todos los trámites</SelectItem>
                  {PROCEDURE_CODES.map((code) => (
                    <SelectItem key={code} value={code}>
                      {code} — {code === "DF-01" ? "Reembolso" : "Adquisición"}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="md:col-span-3">
              <Select
                value={stateFilter}
                onValueChange={(v) => setStateFilter(v as PublicState | "ALL")}
              >
                <SelectTrigger aria-label="Filtrar por estado público">
                  <SelectValue placeholder="Estado público" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="ALL">Todos los estados (11)</SelectItem>
                  {PUBLIC_STATES.map((st) => (
                    <SelectItem key={st} value={st}>
                      {PUBLIC_STATE_LABELS[st]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="md:col-span-1 flex justify-end">
              <Button
                variant="outline"
                size="icon"
                aria-label="Limpiar filtros"
                onClick={resetFilters}
              >
                <RotateCcw className="size-4" aria-hidden="true" />
              </Button>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 border-t border-hairline-subtle pt-3 text-xs">
            <span className="inline-flex items-center gap-1.5 font-medium text-ink-muted">
              <Filter className="size-3.5" aria-hidden="true" />
              Estado de interfaz simulado:
            </span>
            {(
              [
                ["data", "Datos disponibles"],
                ["loading", "Cargando"],
                ["empty", "Vacío"],
                ["error503", "Error 503"],
                ["error412", "ETag 412"],
                ["error403", "Acceso 403"],
              ] as const
            ).map(([mode, label]) => (
              <Button
                key={mode}
                size="sm"
                variant={uiMode === mode ? "default" : "outline"}
                onClick={() => setUiMode(mode)}
              >
                {label}
              </Button>
            ))}
          </div>
        </CardContent>
      </Card>

      {uiMode === "error403" || uiMode === "error412" || uiMode === "error503" ? (
        <ErrorState error={simulatedError} onRetry={() => setUiMode("data")} />
      ) : (
        <DataTable
          columns={columns}
          data={filteredData}
          getRowKey={(row) => row.id}
          isLoading={uiMode === "loading"}
          caption="Listado sintético compatible con ExpedientPage (OpenAPI v1.0.0). Haz clic o presiona Enter en una fila para abrir el detalle."
          emptyTitle="No se encontraron expedientes en esta vista"
          emptyDescription="Ajusta los filtros de código, tipo de trámite o estado público, o restaura los fixtures sintéticos."
          emptyAction={
            <Button variant="outline" size="sm" onClick={resetFilters}>
              Restaurar fixtures sintéticos
            </Button>
          }
          onRowClick={(row) => {
            void navigate({ to: "/expedients/$expedientId", params: { expedientId: row.id } });
          }}
        />
      )}

      <ConfirmActionDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        title="Acción reservada para IMP-012 (Simulación)"
        description="En IMP-012 esta confirmación disparará POST /api/v1/expedients con cabecera Idempotency-Key (UUID v4) y recibirá ETag fuerte para la recuperación de borrador RF-005 vía E02."
        metadataNote="POST /api/v1/expedients · Idempotency-Key: <uuid-v4> · E01 diferida"
        confirmLabel="Registrar simulación local"
        onConfirm={() =>
          setLastFeedback(
            "Confirmación registrada en modo MOCK / DESARROLLO (sin envío HTTP real a FastAPI).",
          )
        }
      />
    </div>
  );
}
