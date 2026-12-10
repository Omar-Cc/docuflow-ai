import * as React from "react";
import { ChevronLeft, ChevronRight, RefreshCw, RotateCcw, Search } from "lucide-react";
import type { ListAuditParams } from "@/api/endpoints";
import { DataTable, PageHeader, RoleGuard, type DataTableColumn } from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { formatLimaDateTime } from "@/lib/formatters";
import type { AuditItem } from "@/types/contracts";
import { useAuditQuery } from "./hooks";

function toIsoStartOfDay(dateStr: string): string | undefined {
  if (!dateStr) return undefined;
  return `${dateStr}T00:00:00Z`;
}

function toIsoEndOfDay(dateStr: string): string | undefined {
  if (!dateStr) return undefined;
  return `${dateStr}T23:59:59Z`;
}

export function AuditPage() {
  const [actionDraft, setActionDraft] = React.useState("");
  const [correlationDraft, setCorrelationDraft] = React.useState("");
  const [fromDraft, setFromDraft] = React.useState("");
  const [toDraft, setToDraft] = React.useState("");

  const [applied, setApplied] = React.useState<{
    action?: string;
    correlationId?: string;
    from?: string;
    to?: string;
  }>({});
  const [cursorStack, setCursorStack] = React.useState<(string | undefined)[]>([undefined]);
  const currentCursor = cursorStack[cursorStack.length - 1];

  const auditParams = React.useMemo<ListAuditParams>(() => {
    const params: ListAuditParams = { limit: 25 };
    if (currentCursor) params.cursor = currentCursor;
    if (applied.action) params.action = applied.action;
    if (applied.correlationId) params.correlationId = applied.correlationId;
    if (applied.from) params.from = applied.from;
    if (applied.to) params.to = applied.to;
    return params;
  }, [applied, currentCursor]);

  const auditQuery = useAuditQuery(auditParams);

  const handleApply = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setCursorStack([undefined]);
    setApplied({
      action: actionDraft.trim() || undefined,
      correlationId: correlationDraft.trim() || undefined,
      from: toIsoStartOfDay(fromDraft),
      to: toIsoEndOfDay(toDraft),
    });
  };

  const handleReset = () => {
    setActionDraft("");
    setCorrelationDraft("");
    setFromDraft("");
    setToDraft("");
    setApplied({});
    setCursorStack([undefined]);
  };

  const items = auditQuery.data?.items ?? [];
  const nextCursor = auditQuery.data?.nextCursor ?? null;

  const columns: DataTableColumn<AuditItem>[] = [
    {
      id: "occurredAt",
      header: "Instante (Lima)",
      cell: (a) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(a.occurredAt)}
        </span>
      ),
    },
    {
      id: "action",
      header: "Acción",
      cell: (a) => <span className="font-mono text-xs font-semibold text-ink">{a.action}</span>,
    },
    {
      id: "actorKind",
      header: "Tipo actor",
      cell: (a) => (
        <Badge variant="secondary" className="font-mono text-[11px]">
          {a.actorKind}
        </Badge>
      ),
    },
    {
      id: "outcome",
      header: "Resultado",
      cell: (a) => (
        <Badge
          variant={
            a.outcome.toUpperCase().includes("OK") || a.outcome.toUpperCase().includes("SUCCESS")
              ? "success"
              : a.outcome.toUpperCase().includes("DENIED") ||
                  a.outcome.toUpperCase().includes("FAIL") ||
                  a.outcome.toUpperCase().includes("ERROR")
                ? "destructive"
                : "secondary"
          }
        >
          {a.outcome}
        </Badge>
      ),
    },
    {
      id: "correlationId",
      header: "Correlation ID",
      cell: (a) => <span className="font-mono text-[11px] text-ink-muted">{a.correlationId}</span>,
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Trazabilidad transaccional · RN-020 / E09"
        title="Auditoría transaccional"
        description="Consulta administrativa de eventos de auditoría persistidos en SQLite. Filtros por acción, correlationId y rango de fechas."
        actions={
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={auditQuery.isFetching}
            onClick={() => void auditQuery.refetch()}
          >
            <RefreshCw
              className={`size-3.5 ${auditQuery.isFetching ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Actualizar
          </Button>
        }
      />

      <RoleGuard allowedRoles={["ADMINISTRADOR"]} resourceLabel="Auditoría general (/admin/audit)">
        <div className="space-y-4">
          <Card>
            <CardContent className="pt-5">
              <form onSubmit={handleApply} className="grid gap-3 md:grid-cols-12 items-end">
                <div className="md:col-span-3 space-y-1">
                  <Label htmlFor="audit-action-filter">Acción</Label>
                  <Input
                    id="audit-action-filter"
                    value={actionDraft}
                    onChange={(e) => setActionDraft(e.target.value)}
                    placeholder="Ej. EXPEDIENT_CREATED"
                  />
                </div>
                <div className="md:col-span-3 space-y-1">
                  <Label htmlFor="audit-corr-filter">Correlation ID (UUID)</Label>
                  <Input
                    id="audit-corr-filter"
                    value={correlationDraft}
                    onChange={(e) => setCorrelationDraft(e.target.value)}
                    placeholder="UUID de correlación"
                  />
                </div>
                <div className="md:col-span-2 space-y-1">
                  <Label htmlFor="audit-from-filter">Desde</Label>
                  <Input
                    id="audit-from-filter"
                    type="date"
                    value={fromDraft}
                    onChange={(e) => setFromDraft(e.target.value)}
                  />
                </div>
                <div className="md:col-span-2 space-y-1">
                  <Label htmlFor="audit-to-filter">Hasta</Label>
                  <Input
                    id="audit-to-filter"
                    type="date"
                    value={toDraft}
                    onChange={(e) => setToDraft(e.target.value)}
                  />
                </div>
                <div className="md:col-span-2 flex gap-2 justify-end">
                  <Button type="submit" size="sm">
                    <Search className="size-3.5" aria-hidden="true" />
                    Filtrar
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="icon"
                    aria-label="Limpiar filtros de auditoría"
                    onClick={handleReset}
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
            getRowKey={(a) => a.id}
            isLoading={auditQuery.isLoading}
            error={auditQuery.error}
            onRetry={() => void auditQuery.refetch()}
            emptyTitle="Sin eventos de auditoría"
            emptyDescription="No se encontraron registros de auditoría para los filtros aplicados."
            caption="Auditoría general E09 restringida exclusivamente a ADMINISTRADOR (sin secretos ni contenido documental)."
          />

          {!auditQuery.isLoading &&
          !auditQuery.isError &&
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
                  disabled={cursorStack.length <= 1 || auditQuery.isFetching}
                  onClick={() => setCursorStack((s) => s.slice(0, -1))}
                >
                  <ChevronLeft className="size-4" aria-hidden="true" />
                  Anterior
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={!nextCursor || auditQuery.isFetching}
                  onClick={() => {
                    if (nextCursor) setCursorStack((s) => [...s, nextCursor]);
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
