import * as React from "react";
import {
  AlertCircle,
  AlertTriangle,
  Bot,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Mail,
  RefreshCw,
  RotateCcw,
  Search,
} from "lucide-react";
import type { ListNotificationsParams, ListRpaJobsParams } from "@/api/endpoints";
import { DataTable, PageHeader, RoleGuard, type DataTableColumn } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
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
import { generateClientIdempotencyKey, useExpedientsListQuery } from "@/features/intake";
import {
  mapReviewApiError,
  NOTIFICATION_STATUS_LABELS,
  NOTIFICATION_WORKFLOW_LABELS,
  RPA_STATUS_LABELS,
  useExpedientNotificationsQuery,
  useRetryRpaJobMutation,
} from "@/features/review";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import { rpaRetryRequestSchema } from "@/schemas/contracts";
import type {
  NotificationListItem,
  NotificationStatus,
  NotificationWorkflow,
  RpaJobListItem,
  RpaJobStatus,
} from "@/types/contracts";
import { useRpaJobsQuery } from "./hooks";

const RPA_STATUSES: readonly RpaJobStatus[] = [
  "PENDING",
  "RUNNING",
  "SUCCEEDED",
  "FAILED",
  "UNCERTAIN",
];

const NOTIF_WORKFLOWS: readonly NotificationWorkflow[] = ["WF-01", "WF-02", "WF-03"];
const NOTIF_STATUSES: readonly NotificationStatus[] = [
  "PENDING",
  "DISPATCHING",
  "ACCEPTED",
  "FAILED",
  "UNCERTAIN",
];

export function AutomationCenterPage() {
  // RPA Queue filters
  const [statusFilter, setStatusFilter] = React.useState<RpaJobStatus | "ALL">("ALL");
  const [codeDraft, setCodeDraft] = React.useState("");
  const [appliedCode, setAppliedCode] = React.useState("");
  const [cursorStack, setCursorStack] = React.useState<(string | undefined)[]>([undefined]);
  const currentCursor = cursorStack[cursorStack.length - 1];

  const rpaParams = React.useMemo<ListRpaJobsParams>(() => {
    const params: ListRpaJobsParams = { limit: 15 };
    if (currentCursor) {
      params.cursor = currentCursor;
    }
    if (statusFilter !== "ALL") {
      params.status = statusFilter;
    }
    if (appliedCode.trim() !== "") {
      params.expedientCode = appliedCode.trim();
    }
    return params;
  }, [appliedCode, currentCursor, statusFilter]);

  const rpaJobsQuery = useRpaJobsQuery(rpaParams);
  const retryMutation = useRetryRpaJobMutation();

  // Retry modal state
  const [retryTarget, setRetryTarget] = React.useState<RpaJobListItem | null>(null);
  const [retryReason, setRetryReason] = React.useState("");
  const [retryError, setRetryError] = React.useState<string | null>(null);
  const [retrySuccess, setRetrySuccess] = React.useState<string | null>(null);
  const pendingKeyRef = React.useRef<{ key: string; targetKey: string } | null>(null);

  // Notifications inspector by expedient (E05)
  const expedientsLookupQuery = useExpedientsListQuery({ limit: 50 });
  const availableExpedients = React.useMemo(
    () => expedientsLookupQuery.data?.items ?? [],
    [expedientsLookupQuery.data?.items],
  );
  const [selectedExpedientId, setSelectedExpedientId] = React.useState<string>("");
  const [workflowFilter, setWorkflowFilter] = React.useState<NotificationWorkflow | "ALL">("ALL");
  const [notifStatusFilter, setNotifStatusFilter] = React.useState<NotificationStatus | "ALL">(
    "ALL",
  );

  const effectiveExpedientId = selectedExpedientId || availableExpedients[0]?.id || "";

  const notifParams = React.useMemo<ListNotificationsParams>(() => {
    const params: ListNotificationsParams = { limit: 25 };
    if (workflowFilter !== "ALL") {
      params.workflow = workflowFilter;
    }
    if (notifStatusFilter !== "ALL") {
      params.status = notifStatusFilter;
    }
    return params;
  }, [notifStatusFilter, workflowFilter]);

  const notificationsQuery = useExpedientNotificationsQuery(
    effectiveExpedientId,
    notifParams,
    Boolean(effectiveExpedientId),
  );

  const handleSearchSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setCursorStack([undefined]);
    setAppliedCode(codeDraft.trim());
  };

  const openRetryDialog = (job: RpaJobListItem) => {
    setRetryError(null);
    setRetryReason("");
    setRetryTarget(job);
  };

  const handleConfirmRetry = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!retryTarget) {
      return;
    }
    setRetryError(null);
    setRetrySuccess(null);

    const parsed = rpaRetryRequestSchema.safeParse({ reason: retryReason.trim() });
    if (!parsed.success) {
      setRetryError(parsed.error.issues[0]?.message ?? "Indica el motivo del reintento.");
      return;
    }

    const ifMatch = buildStrongEtag(retryTarget.version);
    const targetKey = `${retryTarget.id}:${retryTarget.version}:${parsed.data.reason}`;
    const idempotencyKey =
      pendingKeyRef.current?.targetKey === targetKey
        ? pendingKeyRef.current.key
        : generateClientIdempotencyKey();
    pendingKeyRef.current = { key: idempotencyKey, targetKey };

    try {
      const updated = await retryMutation.mutateAsync({
        jobId: retryTarget.id,
        payload: parsed.data,
        ifMatch,
        idempotencyKey,
      });
      pendingKeyRef.current = null;
      setRetrySuccess(
        `Tarea ${retryTarget.expedientCode} reencolada correctamente (estado ${updated.data.status} · v${updated.data.version}).`,
      );
      setRetryTarget(null);
      setRetryReason("");
      void rpaJobsQuery.refetch();
    } catch (err) {
      const mapped = mapReviewApiError(err, "rpa");
      if (!mapped.canSafeRetry) {
        pendingKeyRef.current = null;
      }
      setRetryError(
        mapped.correlationId
          ? `${mapped.title}: ${mapped.message} (Ref: ${mapped.correlationId})`
          : `${mapped.title}: ${mapped.message}`,
      );
      if (mapped.requiresReload) {
        void rpaJobsQuery.refetch();
      }
    }
  };

  const rpaItems = rpaJobsQuery.data?.items ?? [];
  const nextCursor = rpaJobsQuery.data?.nextCursor ?? null;

  const rpaColumns: DataTableColumn<RpaJobListItem>[] = [
    {
      id: "expedientCode",
      header: "Expediente",
      cell: (job) => (
        <div>
          <span className="font-mono font-semibold text-brand-800">{job.expedientCode}</span>
          <span className="block font-mono text-[11px] text-ink-muted">
            ETag {buildStrongEtag(job.version)}
          </span>
        </div>
      ),
    },
    {
      id: "status",
      header: "Estado RPA (D05)",
      cell: (job) => (
        <Badge
          variant={
            job.status === "SUCCEEDED"
              ? "success"
              : job.status === "UNCERTAIN" || job.status === "FAILED"
                ? "destructive"
                : "secondary"
          }
        >
          {RPA_STATUS_LABELS[job.status]}
        </Badge>
      ),
    },
    {
      id: "mode",
      header: "Modo / Intento",
      cell: (job) => (
        <span className="font-mono text-xs text-ink-secondary">
          {job.mode ?? "—"} · #{job.attemptNo ?? 0}
        </span>
      ),
    },
    {
      id: "updatedAt",
      header: "Actualizado (Lima)",
      cell: (job) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(job.updatedAt)}
        </span>
      ),
    },
    {
      id: "actions",
      header: "Acción",
      align: "right",
      cell: (job) =>
        job.status === "FAILED" || job.status === "UNCERTAIN" ? (
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={(e) => {
              e.stopPropagation();
              openRetryDialog(job);
            }}
          >
            <RotateCcw className="size-3.5" aria-hidden="true" />
            {job.status === "UNCERTAIN" ? "Reintentar (conciliar)" : "Reintentar"}
          </Button>
        ) : (
          <span className="text-xs text-ink-muted">—</span>
        ),
    },
  ];

  const notifColumns: DataTableColumn<NotificationListItem>[] = [
    {
      id: "workflow",
      header: "Workflow",
      cell: (n) => (
        <span className="text-xs font-medium text-ink">
          {NOTIFICATION_WORKFLOW_LABELS[n.workflow]}
        </span>
      ),
    },
    {
      id: "status",
      header: "Estado Resend (D16)",
      cell: (n) => (
        <Badge
          variant={
            n.status === "ACCEPTED"
              ? "success"
              : n.status === "FAILED" || n.status === "UNCERTAIN"
                ? "destructive"
                : "warning"
          }
        >
          {NOTIFICATION_STATUS_LABELS[n.status]}
        </Badge>
      ),
    },
    {
      id: "updatedAt",
      header: "Última actualización (Lima)",
      cell: (n) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(n.updatedAt)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Operación RPA y notificaciones"
        title="Centro de automatización y notificaciones"
        description="Supervisión administrativa de la cola UiPath Attended (E06) y seguimiento de notificaciones n8n + Resend Email API (E05 / D16)."
        actions={
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={rpaJobsQuery.isFetching || notificationsQuery.isFetching}
            onClick={() => {
              void rpaJobsQuery.refetch();
              if (effectiveExpedientId) {
                void notificationsQuery.refetch();
              }
            }}
          >
            <RefreshCw
              className={`size-3.5 ${rpaJobsQuery.isFetching ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Actualizar todo
          </Button>
        }
      />

      <RoleGuard
        allowedRoles={["ADMINISTRADOR"]}
        resourceLabel="Centro de automatización RPA (/automation)"
      >
        <div className="space-y-6">
          {retrySuccess ? (
            <Alert variant="success" role="status">
              <CheckCircle2 className="size-4" aria-hidden="true" />
              <AlertTitle>Reintento RPA registrado</AlertTitle>
              <AlertDescription className="text-xs">{retrySuccess}</AlertDescription>
            </Alert>
          ) : null}

          <div className="grid gap-6 xl:grid-cols-12">
            {/* RPA Queue Column */}
            <div className="xl:col-span-7 space-y-4">
              <div className="flex items-center gap-2">
                <Bot className="size-4 text-brand-700" aria-hidden="true" />
                <h2 className="font-display text-base font-semibold text-ink">
                  Cola de registro automatizado (RPA · E06)
                </h2>
              </div>

              <Card>
                <CardContent className="pt-5">
                  <form onSubmit={handleSearchSubmit} className="grid gap-3 sm:grid-cols-12">
                    <div className="sm:col-span-6 flex gap-2">
                      <div className="relative flex-1">
                        <Search
                          className="pointer-events-none absolute top-2.5 left-3 size-4 text-ink-muted"
                          aria-hidden="true"
                        />
                        <Input
                          value={codeDraft}
                          onChange={(e) => setCodeDraft(e.target.value)}
                          placeholder="Filtrar por código de expediente..."
                          className="pl-9"
                          aria-label="Filtrar tareas RPA por código de expediente"
                        />
                      </div>
                      <Button type="submit" variant="secondary">
                        Buscar
                      </Button>
                    </div>

                    <div className="sm:col-span-4">
                      <Select
                        value={statusFilter}
                        onValueChange={(v) => {
                          setCursorStack([undefined]);
                          setStatusFilter(v as RpaJobStatus | "ALL");
                        }}
                      >
                        <SelectTrigger aria-label="Filtrar tareas RPA por estado">
                          <SelectValue placeholder="Estado RPA" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="ALL">Todos los estados</SelectItem>
                          {RPA_STATUSES.map((st) => (
                            <SelectItem key={st} value={st}>
                              {RPA_STATUS_LABELS[st]}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="sm:col-span-2 flex justify-end">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          setCodeDraft("");
                          setAppliedCode("");
                          setStatusFilter("ALL");
                          setCursorStack([undefined]);
                        }}
                      >
                        Limpiar
                      </Button>
                    </div>
                  </form>
                </CardContent>
              </Card>

              <DataTable
                columns={rpaColumns}
                data={rpaItems}
                getRowKey={(j) => j.id}
                isLoading={rpaJobsQuery.isLoading}
                error={rpaJobsQuery.error}
                onRetry={() => void rpaJobsQuery.refetch()}
                emptyTitle="Sin tareas RPA registradas"
                emptyDescription="Las tareas aparecen automáticamente al aprobar un expediente. Solo tareas en estado FAILED o UNCERTAIN admiten reintento administrativo."
                caption="El reintento manual usa If-Match e Idempotency-Key. Las tareas UNCERTAIN se reclaman en modo RECONCILE para evitar duplicados en el portal legacy."
              />

              {!rpaJobsQuery.isLoading &&
              !rpaJobsQuery.isError &&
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
                      disabled={cursorStack.length <= 1 || rpaJobsQuery.isFetching}
                      onClick={() => setCursorStack((s) => s.slice(0, -1))}
                    >
                      <ChevronLeft className="size-4" aria-hidden="true" />
                      Anterior
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={!nextCursor || rpaJobsQuery.isFetching}
                      onClick={() => {
                        if (nextCursor) {
                          setCursorStack((s) => [...s, nextCursor]);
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

            {/* Notifications & Operational Guidance Column */}
            <div className="xl:col-span-5 space-y-4">
              <div className="flex items-center gap-2">
                <Mail className="size-4 text-brand-700" aria-hidden="true" />
                <h2 className="font-display text-base font-semibold text-ink">
                  Notificaciones n8n + Resend por expediente (E05)
                </h2>
              </div>

              <Card>
                <CardContent className="pt-5 space-y-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="notif-expedient-select">Expediente a consultar</Label>
                    <Select
                      value={effectiveExpedientId}
                      onValueChange={setSelectedExpedientId}
                      disabled={availableExpedients.length === 0}
                    >
                      <SelectTrigger id="notif-expedient-select">
                        <SelectValue placeholder="Selecciona un expediente autorizado" />
                      </SelectTrigger>
                      <SelectContent>
                        {availableExpedients.map((exp) => (
                          <SelectItem key={exp.id} value={exp.id}>
                            {exp.code} ({exp.procedureCode} · {exp.state})
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="grid gap-2 sm:grid-cols-2">
                    <Select
                      value={workflowFilter}
                      onValueChange={(v) => setWorkflowFilter(v as NotificationWorkflow | "ALL")}
                    >
                      <SelectTrigger aria-label="Filtrar por workflow">
                        <SelectValue placeholder="Workflow" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="ALL">Todos los workflows</SelectItem>
                        {NOTIF_WORKFLOWS.map((wf) => (
                          <SelectItem key={wf} value={wf}>
                            {wf}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>

                    <Select
                      value={notifStatusFilter}
                      onValueChange={(v) => setNotifStatusFilter(v as NotificationStatus | "ALL")}
                    >
                      <SelectTrigger aria-label="Filtrar por estado de correo">
                        <SelectValue placeholder="Estado correo" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="ALL">Todos los estados</SelectItem>
                        {NOTIF_STATUSES.map((st) => (
                          <SelectItem key={st} value={st}>
                            {NOTIFICATION_STATUS_LABELS[st]}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </CardContent>
              </Card>

              <DataTable
                columns={notifColumns}
                data={notificationsQuery.data?.items ?? []}
                getRowKey={(n) => n.id}
                isLoading={notificationsQuery.isLoading}
                error={notificationsQuery.error}
                onRetry={() => void notificationsQuery.refetch()}
                emptyTitle={
                  effectiveExpedientId
                    ? "Sin notificaciones para este expediente"
                    : "Selecciona un expediente"
                }
                emptyDescription="Los envíos WF-01 (observación), WF-02 (rechazo) y WF-03 (registro confirmado) operan independientemente del estado administrativo (RN-019)."
              />

              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">
                    Guía operativa: RPA atendido y aislamiento de secretos (D05 / D16)
                  </CardTitle>
                  <CardDescription className="text-xs">
                    El robot UiPath Attended se ejecuta de forma atendida en el equipo de
                    integración contra el portal legacy; no es un servicio desatendido ni
                    contenedorizado.
                  </CardDescription>
                </CardHeader>
                <CardContent className="text-xs text-ink-secondary space-y-1.5">
                  <p>
                    • <strong>Aprobado ≠ Registrado:</strong> Solo una confirmación observable del
                    portal con código externo marca el expediente como{" "}
                    <code className="font-mono">REGISTRADO</code>.
                  </p>
                  <p>
                    • <strong>Notificaciones independientes (RN-019):</strong> Un error o estado
                    incierto de Resend/n8n nunca revierte la decisión ni el registro.
                  </p>
                  <p>
                    • <strong>Secretos aislados:</strong> El navegador jamás recibe{" "}
                    <code className="font-mono">RESEND_API_KEY</code>,{" "}
                    <code className="font-mono">UIPATH_API_TOKEN</code> ni{" "}
                    <code className="font-mono">N8N_API_TOKEN</code>.
                  </p>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>

        {/* Admin RPA Retry Dialog */}
        <Dialog
          open={Boolean(retryTarget)}
          onOpenChange={(open) => {
            if (!open) {
              setRetryTarget(null);
            }
          }}
        >
          <DialogContent>
            <form onSubmit={(e) => void handleConfirmRetry(e)} className="space-y-4">
              <DialogHeader>
                <DialogTitle>Reintentar tarea RPA ({retryTarget?.expedientCode ?? ""})</DialogTitle>
                <DialogDescription>
                  {retryTarget?.status === "UNCERTAIN"
                    ? "La tarea está en estado UNCERTAIN. Se reencolará en modo RECONCILE para consultar primero el portal legacy antes de registrar."
                    : "Se reencolará la misma tarea RPA en estado PENDING (If-Match + Idempotency-Key)."}
                </DialogDescription>
              </DialogHeader>

              {retryTarget?.status === "UNCERTAIN" ? (
                <Alert variant="warning">
                  <AlertTriangle className="size-4" aria-hidden="true" />
                  <AlertTitle>Conciliación obligatoria (RN-016)</AlertTitle>
                  <AlertDescription className="text-xs">
                    El operador UiPath verificará si ya existe un registro previo para{" "}
                    <span className="font-mono">{retryTarget.expedientCode}</span> antes de crear
                    uno nuevo.
                  </AlertDescription>
                </Alert>
              ) : null}

              <div className="space-y-1.5">
                <Label htmlFor="automation-retry-reason">Motivo administrativo del reintento</Label>
                <Input
                  id="automation-retry-reason"
                  value={retryReason}
                  onChange={(e) => setRetryReason(e.target.value)}
                  placeholder="Ej. Portal restablecido; reintento autorizado con operador presente"
                />
              </div>

              {retryError ? (
                <Alert variant="destructive" role="alert">
                  <AlertCircle className="size-4" aria-hidden="true" />
                  <AlertDescription className="text-xs">{retryError}</AlertDescription>
                </Alert>
              ) : null}

              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setRetryTarget(null)}>
                  Cancelar
                </Button>
                <Button type="submit" disabled={retryMutation.isPending}>
                  {retryMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  ) : null}
                  Confirmar reintento
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </RoleGuard>
    </div>
  );
}
