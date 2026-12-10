import * as React from "react";
import { useNavigate } from "@tanstack/react-router";
import {
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  RefreshCw,
  RotateCcw,
  Search,
} from "lucide-react";
import type { ListExpedientsParams } from "@/api/endpoints";
import {
  DataTable,
  PageHeader,
  RoleGuard,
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
import { useExpedientsListQuery, useProceduresQuery } from "@/features/intake";
import { formatLimaDateTime } from "@/lib/formatters";
import {
  PROCEDURE_CODES,
  PUBLIC_STATES,
  PUBLIC_STATE_LABELS,
  type Expedient,
  type ProcedureCode,
  type PublicState,
} from "@/types/contracts";

type QueueStateFilter = PublicState | "ALL";

export function ReviewCenterPage() {
  const navigate = useNavigate();

  const [stateFilter, setStateFilter] = React.useState<QueueStateFilter>("EN_EVALUACION");
  const [procedureFilter, setProcedureFilter] = React.useState<ProcedureCode | "ALL">("ALL");
  const [searchDraft, setSearchDraft] = React.useState("");
  const [appliedQuery, setAppliedQuery] = React.useState("");
  const [cursorStack, setCursorStack] = React.useState<(string | undefined)[]>([undefined]);

  const currentCursor = cursorStack[cursorStack.length - 1];

  const listParams = React.useMemo<ListExpedientsParams>(() => {
    const params: ListExpedientsParams = { limit: 15 };
    if (currentCursor) {
      params.cursor = currentCursor;
    }
    if (stateFilter !== "ALL") {
      params.state = stateFilter;
    }
    if (procedureFilter !== "ALL") {
      params.procedureCode = procedureFilter;
    }
    if (appliedQuery.trim() !== "") {
      params.q = appliedQuery.trim();
    }
    return params;
  }, [appliedQuery, currentCursor, procedureFilter, stateFilter]);

  const proceduresQuery = useProceduresQuery();
  const queueQuery = useExpedientsListQuery(listParams);

  const procedureNameMap = React.useMemo(() => {
    const map = new Map<ProcedureCode, string>();
    for (const p of proceduresQuery.data ?? []) {
      map.set(p.code, p.name);
    }
    return map;
  }, [proceduresQuery.data]);

  const items = queueQuery.data?.items ?? [];
  const nextCursor = queueQuery.data?.nextCursor ?? null;

  const handleApplySearch = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setCursorStack([undefined]);
    setAppliedQuery(searchDraft.trim());
  };

  const resetFilters = () => {
    setSearchDraft("");
    setAppliedQuery("");
    setProcedureFilter("ALL");
    setStateFilter("EN_EVALUACION");
    setCursorStack([undefined]);
  };

  const columns: DataTableColumn<Expedient>[] = [
    {
      id: "code",
      header: "Expediente",
      cell: (row) => (
        <div className="space-y-0.5">
          <span className="font-mono text-sm font-semibold text-brand-800">{row.code}</span>
          <span className="block font-mono text-[11px] text-ink-muted">v{row.version}</span>
        </div>
      ),
    },
    {
      id: "procedure",
      header: "Trámite",
      cell: (row) => (
        <div className="space-y-0.5">
          <Badge variant="outline" className="font-mono">
            {row.procedureCode}
          </Badge>
          <span className="block text-xs text-ink-secondary">
            {procedureNameMap.get(row.procedureCode) ??
              (row.procedureCode === "DF-01" ? "Reembolso de gastos" : "Solicitud de adquisición")}
          </span>
        </div>
      ),
    },
    {
      id: "state",
      header: "Estado actual",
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
    {
      id: "action",
      header: "Evaluación",
      align: "right",
      cell: (row) => (
        <Button
          type="button"
          size="sm"
          variant={row.state === "EN_EVALUACION" ? "default" : "outline"}
          onClick={(event) => {
            event.stopPropagation();
            void navigate({
              to: "/expedients/$expedientId",
              params: { expedientId: row.id },
            });
          }}
        >
          <ClipboardCheck className="size-3.5" aria-hidden="true" />
          {row.state === "EN_EVALUACION" ? "Evaluar expediente" : "Abrir revisión"}
        </Button>
      ),
    },
  ];

  const quickPresets: { label: string; state: QueueStateFilter }[] = [
    { label: "En evaluación", state: "EN_EVALUACION" },
    { label: "Procesando IA", state: "EN_PROCESAMIENTO_IA" },
    { label: "Presentados", state: "PRESENTADO" },
    { label: "Observados", state: "OBSERVADO" },
    { label: "Todos", state: "ALL" },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Operación de evaluación"
        title="Centro de revisión documental"
        description="Bandeja de expedientes asignados para inspeccionar originales, campos extraídos, validaciones deterministas, correcciones y decisiones humanas."
        actions={
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={queueQuery.isFetching}
            onClick={() => void queueQuery.refetch()}
          >
            <RefreshCw
              className={`size-3.5 ${queueQuery.isFetching ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Actualizar bandeja
          </Button>
        }
      />

      <RoleGuard
        allowedRoles={["EVALUADOR", "ADMINISTRADOR"]}
        resourceLabel="Centro de revisión documental (/review)"
      >
        <div className="space-y-4">
          {/* Quick state filter presets */}
          <div
            className="flex flex-wrap items-center gap-2"
            role="group"
            aria-label="Filtros rápidos de bandeja"
          >
            {quickPresets.map((preset) => (
              <Button
                key={preset.state}
                type="button"
                size="sm"
                variant={stateFilter === preset.state ? "default" : "outline"}
                onClick={() => {
                  setCursorStack([undefined]);
                  setStateFilter(preset.state);
                }}
              >
                {preset.label}
              </Button>
            ))}
          </div>

          {/* Search & Filter bar */}
          <Card>
            <CardContent className="pt-5">
              <form onSubmit={handleApplySearch} className="grid gap-3 md:grid-cols-12">
                <div className="md:col-span-5 flex gap-2">
                  <div className="relative flex-1">
                    <Search
                      className="pointer-events-none absolute top-2.5 left-3 size-4 text-ink-muted"
                      aria-hidden="true"
                    />
                    <Input
                      value={searchDraft}
                      onChange={(e) => setSearchDraft(e.target.value)}
                      placeholder="Buscar expediente por código..."
                      className="pl-9"
                      aria-label="Buscar expediente en bandeja de revisión"
                    />
                  </div>
                  <Button type="submit" variant="secondary">
                    Buscar
                  </Button>
                </div>

                <div className="md:col-span-3">
                  <Select
                    value={procedureFilter}
                    onValueChange={(value) => {
                      setCursorStack([undefined]);
                      setProcedureFilter(value as ProcedureCode | "ALL");
                    }}
                  >
                    <SelectTrigger aria-label="Filtrar por trámite">
                      <SelectValue placeholder="Tipo de trámite" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="ALL">Todos los trámites</SelectItem>
                      {PROCEDURE_CODES.map((code) => (
                        <SelectItem key={code} value={code}>
                          {code} — {procedureNameMap.get(code) ?? code}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="md:col-span-3">
                  <Select
                    value={stateFilter}
                    onValueChange={(value) => {
                      setCursorStack([undefined]);
                      setStateFilter(value as QueueStateFilter);
                    }}
                  >
                    <SelectTrigger aria-label="Filtrar por estado">
                      <SelectValue placeholder="Estado" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="ALL">Todos los estados</SelectItem>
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
                    type="button"
                    variant="outline"
                    size="icon"
                    aria-label="Restablecer filtros de bandeja"
                    onClick={resetFilters}
                  >
                    <RotateCcw className="size-4" aria-hidden="true" />
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <DataTable
            columns={columns}
            data={items}
            getRowKey={(row) => row.id}
            isLoading={queueQuery.isLoading}
            error={queueQuery.error}
            onRetry={() => void queueQuery.refetch()}
            caption="Expedientes dentro de tu alcance autorizado. Selecciona un expediente para abrir sus documentos, extracciones, validaciones y decisión."
            emptyTitle="Sin expedientes en esta vista"
            emptyDescription={
              stateFilter === "EN_EVALUACION"
                ? "No tienes expedientes pendientes en estado En evaluación actualmente."
                : "No se encontraron expedientes que coincidan con los filtros seleccionados."
            }
            emptyAction={
              stateFilter !== "ALL" || procedureFilter !== "ALL" || appliedQuery !== "" ? (
                <Button type="button" variant="outline" size="sm" onClick={resetFilters}>
                  Restablecer filtros
                </Button>
              ) : undefined
            }
            onRowClick={(row) => {
              void navigate({
                to: "/expedients/$expedientId",
                params: { expedientId: row.id },
              });
            }}
          />

          {!queueQuery.isLoading &&
          !queueQuery.isError &&
          (cursorStack.length > 1 || nextCursor) ? (
            <div className="flex items-center justify-between rounded-lg border border-hairline bg-surface px-4 py-3 text-sm">
              <span className="text-xs text-ink-muted">
                Página <strong className="text-ink">{cursorStack.length}</strong>
              </span>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={cursorStack.length <= 1 || queueQuery.isFetching}
                  onClick={() => setCursorStack((stack) => stack.slice(0, -1))}
                >
                  <ChevronLeft className="size-4" aria-hidden="true" />
                  Anterior
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={!nextCursor || queueQuery.isFetching}
                  onClick={() => {
                    if (nextCursor) {
                      setCursorStack((stack) => [...stack, nextCursor]);
                    }
                  }}
                >
                  Siguiente
                  <ChevronRight className="size-4" aria-hidden="true" />
                </Button>
              </div>
            </div>
          ) : null}
        </div>
      </RoleGuard>
    </div>
  );
}
