import * as React from "react";
import { Link, useNavigate } from "@tanstack/react-router";
import {
  ChevronLeft,
  ChevronRight,
  Eye,
  FilePlus2,
  FolderOpen,
  RefreshCw,
  RotateCcw,
  Search,
} from "lucide-react";
import type { ListExpedientsParams } from "@/api/endpoints";
import { DataTable, PageHeader, StatusBadge, type DataTableColumn } from "@/components/shared";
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
import { useAuth } from "@/features/identity/auth-context";
import { mapIntakeApiError, useExpedientsListQuery, useProceduresQuery } from "@/features/intake";
import { formatLimaDateTime } from "@/lib/formatters";
import {
  PROCEDURE_CODES,
  PUBLIC_STATES,
  PUBLIC_STATE_LABELS,
  type Expedient,
  type ProcedureCode,
  type PublicState,
} from "@/types/contracts";

const PAGE_SIZE_OPTIONS = [10, 25, 50] as const;

export function ExpedientsPage() {
  const navigate = useNavigate();
  const { actor } = useAuth();
  const role = actor?.role ?? "SOLICITANTE";

  const [searchDraft, setSearchDraft] = React.useState("");
  const [appliedQuery, setAppliedQuery] = React.useState("");
  const [procedureFilter, setProcedureFilter] = React.useState<ProcedureCode | "ALL">("ALL");
  const [stateFilter, setStateFilter] = React.useState<PublicState | "ALL">("ALL");
  const [pageSize, setPageSize] = React.useState<number>(10);
  const [cursorStack, setCursorStack] = React.useState<(string | undefined)[]>([undefined]);

  const currentCursor = cursorStack[cursorStack.length - 1];

  const listParams = React.useMemo<ListExpedientsParams>(() => {
    const params: ListExpedientsParams = { limit: pageSize };
    if (currentCursor) {
      params.cursor = currentCursor;
    }
    if (procedureFilter !== "ALL") {
      params.procedureCode = procedureFilter;
    }
    if (stateFilter !== "ALL") {
      params.state = stateFilter;
    }
    if (appliedQuery.trim() !== "") {
      params.q = appliedQuery.trim();
    }
    return params;
  }, [appliedQuery, currentCursor, pageSize, procedureFilter, stateFilter]);

  const proceduresQuery = useProceduresQuery();
  const expedientsQuery = useExpedientsListQuery(listParams);

  const procedureNameMap = React.useMemo(() => {
    const map = new Map<ProcedureCode, string>();
    for (const proc of proceduresQuery.data ?? []) {
      map.set(proc.code, proc.name);
    }
    return map;
  }, [proceduresQuery.data]);

  const items = expedientsQuery.data?.items ?? [];
  const nextCursor = expedientsQuery.data?.nextCursor ?? null;

  const hasActiveFilters =
    appliedQuery.trim() !== "" || procedureFilter !== "ALL" || stateFilter !== "ALL";

  const handleApplySearch = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setCursorStack([undefined]);
    setAppliedQuery(searchDraft.trim());
  };

  const handleProcedureChange = (value: ProcedureCode | "ALL") => {
    setCursorStack([undefined]);
    setProcedureFilter(value);
  };

  const handleStateChange = (value: PublicState | "ALL") => {
    setCursorStack([undefined]);
    setStateFilter(value);
  };

  const handlePageSizeChange = (value: string) => {
    const nextSize = Number.parseInt(value, 10);
    if (!Number.isNaN(nextSize) && nextSize >= 1 && nextSize <= 100) {
      setCursorStack([undefined]);
      setPageSize(nextSize);
    }
  };

  const resetFilters = () => {
    setSearchDraft("");
    setAppliedQuery("");
    setProcedureFilter("ALL");
    setStateFilter("ALL");
    setCursorStack([undefined]);
  };

  const pageTitle =
    role === "SOLICITANTE"
      ? "Mis expedientes"
      : role === "EVALUADOR"
        ? "Expedientes asignados"
        : "Expedientes";

  const pageDescription =
    role === "SOLICITANTE"
      ? "Consulta tus solicitudes, retoma borradores guardados y gestiona sus documentos adjuntos."
      : role === "EVALUADOR"
        ? "Listado de expedientes asignados a tu cuenta según las reglas de acceso vigentes."
        : "Expedientes propios o asignados a tu cuenta. Los casos sin asignar se consultan desde la bandeja de asignaciones.";

  const columns: DataTableColumn<Expedient>[] = [
    {
      id: "code",
      header: "Código",
      cell: (row) => (
        <div className="space-y-0.5">
          <span className="font-mono text-sm font-semibold text-brand-800">{row.code}</span>
          <span className="block font-mono text-[11px] text-ink-muted">Versión v{row.version}</span>
        </div>
      ),
    },
    {
      id: "procedure",
      header: "Tipo de trámite",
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
      header: "Estado",
      cell: (row) => <StatusBadge state={row.state} />,
    },
    {
      id: "assignment",
      header: "Asignación",
      cell: (row) =>
        row.assigneeId ? (
          <span className="text-xs font-medium text-ink-secondary">Evaluador asignado</span>
        ) : (
          <Badge variant="warning">Sin asignar</Badge>
        ),
    },
    {
      id: "updatedAt",
      header: "Última actualización",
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
      cell: (row) => {
        const isResumableDraft = role === "SOLICITANTE" && row.state === "BORRADOR";
        return (
          <Button
            type="button"
            variant={isResumableDraft ? "default" : "ghost"}
            size="sm"
            onClick={(event) => {
              event.stopPropagation();
              void navigate({
                to: "/expedients/$expedientId",
                params: { expedientId: row.id },
              });
            }}
          >
            {isResumableDraft ? (
              <>
                <FolderOpen className="size-3.5" aria-hidden="true" />
                Retomar borrador
              </>
            ) : (
              <>
                <Eye className="size-3.5" aria-hidden="true" />
                Abrir detalle
              </>
            )}
          </Button>
        );
      },
    },
  ];

  const listError = expedientsQuery.error ? mapIntakeApiError(expedientsQuery.error, "list") : null;

  return (
    <div className="space-y-7 lg:space-y-8">
      <PageHeader
        eyebrow="Operación documental"
        title={pageTitle}
        description={pageDescription}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={expedientsQuery.isFetching}
              onClick={() => void expedientsQuery.refetch()}
            >
              <RefreshCw
                className={`size-3.5 ${expedientsQuery.isFetching ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Actualizar
            </Button>
            {role === "SOLICITANTE" ? (
              <Button asChild>
                <Link to="/expedients/new">
                  <FilePlus2 className="size-4" aria-hidden="true" />
                  Nueva solicitud
                </Link>
              </Button>
            ) : null}
          </div>
        }
      />

      {/* Contractual Filters Bar */}
      <Card>
        <CardContent className="space-y-5 pt-6">
          <form
            onSubmit={handleApplySearch}
            className="grid items-end gap-4 sm:grid-cols-2 xl:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)_minmax(0,1fr)_auto]"
          >
            <div className="min-w-0 space-y-2 sm:col-span-2 xl:col-span-1">
              <label
                htmlFor="expedient-search"
                className="block text-xs font-semibold text-ink-secondary"
              >
                Buscar por código público
              </label>
              <div className="flex gap-2">
                <div className="relative min-w-0 flex-1">
                  <Search
                    className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-muted"
                    aria-hidden="true"
                  />
                  <Input
                    id="expedient-search"
                    value={searchDraft}
                    onChange={(event) => setSearchDraft(event.target.value)}
                    placeholder="Buscar por código…"
                    className="h-10 pl-9"
                    maxLength={100}
                  />
                </div>
                <Button type="submit" variant="secondary" className="h-10">
                  Buscar
                </Button>
              </div>
            </div>

            <div className="min-w-0 space-y-2">
              <label
                htmlFor="expedient-procedure-filter"
                className="block text-xs font-semibold text-ink-secondary"
              >
                Tipo de trámite
              </label>
              <Select
                value={procedureFilter}
                onValueChange={(value) => handleProcedureChange(value as ProcedureCode | "ALL")}
              >
                <SelectTrigger
                  id="expedient-procedure-filter"
                  aria-label="Filtrar por tipo de trámite"
                  className="h-10 w-full"
                >
                  <SelectValue placeholder="Tipo de trámite" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="ALL">Todos los trámites</SelectItem>
                  {(proceduresQuery.data?.map((p) => p.code) ?? [...PROCEDURE_CODES]).map(
                    (code) => (
                      <SelectItem key={code} value={code}>
                        {code} —{" "}
                        {procedureNameMap.get(code) ??
                          (code === "DF-01" ? "Reembolso de gastos" : "Solicitud de adquisición")}
                      </SelectItem>
                    ),
                  )}
                </SelectContent>
              </Select>
            </div>

            <div className="min-w-0 space-y-2">
              <label
                htmlFor="expedient-state-filter"
                className="block text-xs font-semibold text-ink-secondary"
              >
                Estado
              </label>
              <Select
                value={stateFilter}
                onValueChange={(value) => handleStateChange(value as PublicState | "ALL")}
              >
                <SelectTrigger
                  id="expedient-state-filter"
                  aria-label="Filtrar por estado"
                  className="h-10 w-full"
                >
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

            <div className="flex justify-end sm:col-span-2 xl:col-span-1">
              <Button
                type="button"
                variant="outline"
                className="h-10"
                aria-label="Limpiar filtros"
                onClick={resetFilters}
                disabled={!hasActiveFilters && searchDraft === ""}
              >
                <RotateCcw className="size-4" aria-hidden="true" />
                Limpiar
              </Button>
            </div>
          </form>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-hairline-subtle pt-4 text-xs text-ink-muted">
            <span>
              {expedientsQuery.isLoading
                ? "Consultando expedientes autorizados..."
                : `Mostrando ${items.length} ${items.length === 1 ? "expediente" : "expedientes"} en página ${cursorStack.length}.`}
            </span>
            <div className="flex items-center gap-2">
              <label htmlFor="page-size-select" className="text-xs text-ink-muted">
                Registros por página:
              </label>
              <Select value={String(pageSize)} onValueChange={handlePageSizeChange}>
                <SelectTrigger id="page-size-select" className="h-8 w-20 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {PAGE_SIZE_OPTIONS.map((size) => (
                    <SelectItem key={size} value={String(size)}>
                      {size}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      <DataTable
        columns={columns}
        data={items}
        getRowKey={(row) => row.id}
        isLoading={expedientsQuery.isLoading}
        error={listError ? expedientsQuery.error : undefined}
        onRetry={() => void expedientsQuery.refetch()}
        caption="Listado autorizado de expedientes"
        emptyTitle={
          hasActiveFilters
            ? "No se encontraron expedientes con estos filtros"
            : role === "SOLICITANTE"
              ? "Aún no tienes expedientes registrados"
              : "No tienes expedientes asignados actualmente"
        }
        emptyDescription={
          hasActiveFilters
            ? "Ajusta la búsqueda o limpia los filtros para ver todos los expedientes disponibles para tu cuenta."
            : role === "SOLICITANTE"
              ? "Crea tu primera solicitud de reembolso o adquisición para comenzar a adjuntar tus documentos."
              : "Cuando existan expedientes dentro de tu alcance autorizado aparecerán listados aquí."
        }
        emptyAction={
          hasActiveFilters ? (
            <Button variant="outline" size="sm" onClick={resetFilters}>
              Limpiar filtros
            </Button>
          ) : role === "SOLICITANTE" ? (
            <Button asChild size="sm">
              <Link to="/expedients/new">
                <FilePlus2 className="size-4" aria-hidden="true" />
                Crear nueva solicitud
              </Link>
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

      {/* Keyset Cursor Pagination Controls */}
      {!expedientsQuery.isLoading &&
      !expedientsQuery.isError &&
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
              disabled={cursorStack.length <= 1 || expedientsQuery.isFetching}
              onClick={() => setCursorStack((stack) => stack.slice(0, -1))}
            >
              <ChevronLeft className="size-4" aria-hidden="true" />
              Anterior
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={!nextCursor || expedientsQuery.isFetching}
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
  );
}
