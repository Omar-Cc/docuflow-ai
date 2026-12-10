import * as React from "react";
import {
  AlertCircle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Loader2,
  RefreshCw,
  UserCheck,
} from "lucide-react";
import { isApiError } from "@/api/errors";
import {
  DataTable,
  PageHeader,
  RoleGuard,
  StatusBadge,
  type DataTableColumn,
} from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { generateClientIdempotencyKey, useExpedientsListQuery } from "@/features/intake";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import { assignmentRequestSchema } from "@/schemas/contracts";
import { HUMAN_ROLE_LABELS, type AssignmentQueueItem, type Expedient } from "@/types/contracts";
import { useAssignExpedientMutation, useUnassignedExpedientsQuery, useUsersQuery } from "./hooks";

interface AssignmentTarget {
  id: string;
  code: string;
  version: number;
  currentAssigneeId: string | null;
}

export function AssignmentsPage() {
  const [activeTab, setActiveTab] = React.useState<"unassigned" | "reassign">("unassigned");
  const [unassignedCursors, setUnassignedCursors] = React.useState<(string | undefined)[]>([
    undefined,
  ]);
  const [assignedCursors, setAssignedCursors] = React.useState<(string | undefined)[]>([undefined]);

  const unassignedQuery = useUnassignedExpedientsQuery({
    cursor: unassignedCursors[unassignedCursors.length - 1],
    limit: 15,
  });

  const allExpedientsQuery = useExpedientsListQuery(
    {
      cursor: assignedCursors[assignedCursors.length - 1],
      limit: 15,
    },
    activeTab === "reassign",
  );

  // Active evaluators and administrators are eligible for assignment per D04 / authorization-matrix
  const activeUsersQuery = useUsersQuery({ isActive: true, limit: 100 });
  const eligibleAssignees = React.useMemo(
    () =>
      (activeUsersQuery.data?.items ?? []).filter(
        (u) => u.isActive && (u.role === "EVALUADOR" || u.role === "ADMINISTRADOR"),
      ),
    [activeUsersQuery.data?.items],
  );

  const assignMutation = useAssignExpedientMutation();

  const [target, setTarget] = React.useState<AssignmentTarget | null>(null);
  const [assigneeId, setAssigneeId] = React.useState("");
  const [reason, setReason] = React.useState("");
  const [formError, setFormError] = React.useState<string | null>(null);
  const [successNotice, setSuccessNotice] = React.useState<string | null>(null);

  const openAssignDialog = (item: AssignmentTarget) => {
    setFormError(null);
    setTarget(item);
    setAssigneeId(item.currentAssigneeId ?? eligibleAssignees[0]?.id ?? "");
    setReason("");
  };

  const handleAssignSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!target) return;
    setFormError(null);
    setSuccessNotice(null);

    const parsed = assignmentRequestSchema.safeParse({
      assigneeId,
      reason: reason.trim(),
    });
    if (!parsed.success) {
      setFormError(
        parsed.error.issues[0]?.message ?? "Selecciona un evaluador e indica el motivo.",
      );
      return;
    }

    try {
      const result = await assignMutation.mutateAsync({
        expedientId: target.id,
        payload: parsed.data,
        ifMatch: buildStrongEtag(target.version),
        idempotencyKey: generateClientIdempotencyKey(),
      });
      const assignedUser = eligibleAssignees.find((u) => u.id === result.data.assigneeId);
      setTarget(null);
      setSuccessNotice(
        `Expediente ${target.code} asignado a ${
          assignedUser ? assignedUser.displayName : result.data.assigneeId
        } (versión v${result.data.version}).`,
      );
      void unassignedQuery.refetch();
      void allExpedientsQuery.refetch();
    } catch (err) {
      const msg = isApiError(err)
        ? `${err.message} (HTTP ${err.status}${err.correlationId ? ` · Ref: ${err.correlationId}` : ""})`
        : "No se pudo completar la asignación.";
      setFormError(msg);
      if (isApiError(err) && (err.isPreconditionFailed || err.isConflict)) {
        void unassignedQuery.refetch();
        void allExpedientsQuery.refetch();
      }
    }
  };

  const unassignedColumns: DataTableColumn<AssignmentQueueItem>[] = [
    {
      id: "code",
      header: "Código",
      cell: (item) => (
        <div>
          <span className="font-mono font-semibold text-brand-800">{item.code}</span>
          <span className="block font-mono text-[11px] text-ink-muted">
            ETag {buildStrongEtag(item.version)}
          </span>
        </div>
      ),
    },
    {
      id: "procedureCode",
      header: "Trámite",
      cell: (item) => (
        <Badge variant="outline" className="font-mono">
          {item.procedureCode}
        </Badge>
      ),
    },
    {
      id: "state",
      header: "Estado público",
      cell: (item) => <StatusBadge state={item.state} />,
    },
    {
      id: "updatedAt",
      header: "Actualizado (Lima)",
      cell: (item) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(item.updatedAt)}
        </span>
      ),
    },
    {
      id: "action",
      header: "Asignación",
      align: "right",
      cell: (item) => (
        <Button
          type="button"
          size="sm"
          onClick={(e) => {
            e.stopPropagation();
            openAssignDialog({
              id: item.id,
              code: item.code,
              version: item.version,
              currentAssigneeId: null,
            });
          }}
        >
          <UserCheck className="size-3.5" aria-hidden="true" />
          Asignar evaluador
        </Button>
      ),
    },
  ];

  const reassignColumns: DataTableColumn<Expedient>[] = [
    {
      id: "code",
      header: "Código",
      cell: (item) => (
        <div>
          <span className="font-mono font-semibold text-brand-800">{item.code}</span>
          <span className="block font-mono text-[11px] text-ink-muted">
            ETag {buildStrongEtag(item.version)}
          </span>
        </div>
      ),
    },
    {
      id: "procedureCode",
      header: "Trámite",
      cell: (item) => (
        <Badge variant="outline" className="font-mono">
          {item.procedureCode}
        </Badge>
      ),
    },
    {
      id: "state",
      header: "Estado",
      cell: (item) => <StatusBadge state={item.state} />,
    },
    {
      id: "assignee",
      header: "Asignación actual",
      cell: (item) => {
        if (!item.assigneeId) return <Badge variant="warning">Sin asignar</Badge>;
        const match = eligibleAssignees.find((u) => u.id === item.assigneeId);
        return (
          <span className="text-xs text-ink-secondary">
            {match ? match.displayName : item.assigneeId.slice(0, 8)}
          </span>
        );
      },
    },
    {
      id: "action",
      header: "Reasignar",
      align: "right",
      cell: (item) => (
        <Button
          type="button"
          size="sm"
          variant="outline"
          onClick={(e) => {
            e.stopPropagation();
            openAssignDialog({
              id: item.id,
              code: item.code,
              version: item.version,
              currentAssigneeId: item.assigneeId,
            });
          }}
        >
          <UserCheck className="size-3.5" aria-hidden="true" />
          Reasignar
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Gestión de carga · D04 / E08"
        title="Asignaciones y reasignaciones"
        description="Cola operativa mínima de expedientes sin evaluador asignado y reasignación auditada (If-Match + Idempotency-Key). No habilita acceso al contenido documental de expedientes ajenos."
        actions={
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={unassignedQuery.isFetching || allExpedientsQuery.isFetching}
            onClick={() => {
              void unassignedQuery.refetch();
              void activeUsersQuery.refetch();
              if (activeTab === "reassign") void allExpedientsQuery.refetch();
            }}
          >
            <RefreshCw
              className={`size-3.5 ${unassignedQuery.isFetching ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Actualizar
          </Button>
        }
      />

      <RoleGuard
        allowedRoles={["ADMINISTRADOR"]}
        resourceLabel="Cola sin asignar (/admin/assignments)"
      >
        <div className="space-y-4">
          {successNotice ? (
            <Alert variant="success" role="status">
              <CheckCircle2 className="size-4" aria-hidden="true" />
              <AlertTitle>Asignación registrada</AlertTitle>
              <AlertDescription className="text-xs">{successNotice}</AlertDescription>
            </Alert>
          ) : null}

          <Tabs
            value={activeTab}
            onValueChange={(v) => setActiveTab(v as "unassigned" | "reassign")}
          >
            <TabsList>
              <TabsTrigger value="unassigned">Cola sin asignar</TabsTrigger>
              <TabsTrigger value="reassign">Reasignar expedientes</TabsTrigger>
            </TabsList>

            <TabsContent value="unassigned" className="space-y-4">
              <DataTable
                columns={unassignedColumns}
                data={unassignedQuery.data?.items ?? []}
                getRowKey={(row) => row.id}
                isLoading={unassignedQuery.isLoading}
                error={unassignedQuery.error}
                onRetry={() => void unassignedQuery.refetch()}
                emptyTitle="Sin expedientes pendientes de asignación"
                emptyDescription="Todos los expedientes visibles cuentan actualmente con evaluador asignado."
                caption="Proyección mínima GET /api/v1/expedients?assignmentState=UNASSIGNED."
              />

              {unassignedCursors.length > 1 || unassignedQuery.data?.nextCursor ? (
                <div className="flex items-center justify-between rounded-lg border border-hairline bg-surface px-4 py-3 text-sm">
                  <span className="text-xs text-ink-muted">Página {unassignedCursors.length}</span>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={unassignedCursors.length <= 1}
                      onClick={() => setUnassignedCursors((s) => s.slice(0, -1))}
                    >
                      <ChevronLeft className="size-4" aria-hidden="true" />
                      Anterior
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={!unassignedQuery.data?.nextCursor}
                      onClick={() => {
                        const next = unassignedQuery.data?.nextCursor;
                        if (next) setUnassignedCursors((s) => [...s, next]);
                      }}
                    >
                      Siguiente
                      <ChevronRight className="size-4" aria-hidden="true" />
                    </Button>
                  </div>
                </div>
              ) : null}
            </TabsContent>

            <TabsContent value="reassign" className="space-y-4">
              <DataTable
                columns={reassignColumns}
                data={allExpedientsQuery.data?.items ?? []}
                getRowKey={(row) => row.id}
                isLoading={allExpedientsQuery.isLoading}
                error={allExpedientsQuery.error}
                onRetry={() => void allExpedientsQuery.refetch()}
                emptyTitle="Sin expedientes disponibles para reasignación"
                emptyDescription="No hay expedientes dentro del alcance listado para reasignar."
                caption="Un evaluador desasignado pierde acceso al detalle del expediente desde la siguiente solicitud (D04)."
              />

              {assignedCursors.length > 1 || allExpedientsQuery.data?.nextCursor ? (
                <div className="flex items-center justify-between rounded-lg border border-hairline bg-surface px-4 py-3 text-sm">
                  <span className="text-xs text-ink-muted">Página {assignedCursors.length}</span>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={assignedCursors.length <= 1}
                      onClick={() => setAssignedCursors((s) => s.slice(0, -1))}
                    >
                      <ChevronLeft className="size-4" aria-hidden="true" />
                      Anterior
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={!allExpedientsQuery.data?.nextCursor}
                      onClick={() => {
                        const next = allExpedientsQuery.data?.nextCursor;
                        if (next) setAssignedCursors((s) => [...s, next]);
                      }}
                    >
                      Siguiente
                      <ChevronRight className="size-4" aria-hidden="true" />
                    </Button>
                  </div>
                </div>
              ) : null}
            </TabsContent>
          </Tabs>
        </div>

        <Dialog
          open={Boolean(target)}
          onOpenChange={(open) => {
            if (!open) setTarget(null);
          }}
        >
          <DialogContent>
            <form onSubmit={(e) => void handleAssignSubmit(e)} className="space-y-4">
              <DialogHeader>
                <DialogTitle>
                  {target?.currentAssigneeId ? "Reasignar" : "Asignar"} expediente ({target?.code})
                </DialogTitle>
                <DialogDescription>
                  Solo usuarios activos con rol Evaluador o Administrador son elegibles (D04). Se
                  envía If-Match {target ? buildStrongEtag(target.version) : ""}.
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-3">
                <div className="space-y-1">
                  <Label htmlFor="assign-user-select">Evaluador / Administrador asignado</Label>
                  <Select value={assigneeId} onValueChange={setAssigneeId}>
                    <SelectTrigger id="assign-user-select">
                      <SelectValue placeholder="Selecciona un evaluador activo" />
                    </SelectTrigger>
                    <SelectContent>
                      {eligibleAssignees.map((u) => (
                        <SelectItem key={u.id} value={u.id}>
                          {u.displayName} ({HUMAN_ROLE_LABELS[u.role]} · {u.login})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1">
                  <Label htmlFor="assign-reason-input">Motivo de asignación (obligatorio)</Label>
                  <Input
                    id="assign-reason-input"
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    placeholder="Ej. Distribución operativa de carga diaria"
                  />
                </div>
              </div>

              {formError ? (
                <Alert variant="destructive" role="alert">
                  <AlertCircle className="size-4" aria-hidden="true" />
                  <AlertDescription className="text-xs">{formError}</AlertDescription>
                </Alert>
              ) : null}

              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setTarget(null)}>
                  Cancelar
                </Button>
                <Button
                  type="submit"
                  disabled={assignMutation.isPending || eligibleAssignees.length === 0}
                >
                  {assignMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  ) : null}
                  Confirmar asignación
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </RoleGuard>
    </div>
  );
}
