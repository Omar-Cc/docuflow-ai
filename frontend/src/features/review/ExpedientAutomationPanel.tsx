import * as React from "react";
import {
  AlertCircle,
  AlertTriangle,
  Bot,
  CheckCircle2,
  Loader2,
  Mail,
  RefreshCw,
  RotateCcw,
} from "lucide-react";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/shared";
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
import { generateClientIdempotencyKey } from "@/features/intake/idempotency";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import { rpaRetryRequestSchema } from "@/schemas/contracts";
import type { Expedient, HumanRole } from "@/types/contracts";
import {
  NOTIFICATION_STATUS_LABELS,
  NOTIFICATION_WORKFLOW_LABELS,
  RPA_STATUS_LABELS,
} from "./constants";
import { mapReviewApiError } from "./errors";
import { useExpedientNotificationsQuery, useRetryRpaJobMutation } from "./hooks";

export interface ExpedientAutomationPanelProps {
  expedient: Expedient;
  role: HumanRole;
  onRefreshExpedient: () => void;
}

export function ExpedientAutomationPanel({
  expedient,
  role,
  onRefreshExpedient,
}: ExpedientAutomationPanelProps) {
  const notificationsQuery = useExpedientNotificationsQuery(expedient.id, { limit: 50 });
  const retryMutation = useRetryRpaJobMutation(expedient.id);

  const [retryOpen, setRetryOpen] = React.useState(false);
  const [retryReason, setRetryReason] = React.useState("");
  const [retryError, setRetryError] = React.useState<string | null>(null);
  const [retrySuccess, setRetrySuccess] = React.useState<string | null>(null);
  const pendingKeyRef = React.useRef<string | null>(null);

  const rpaJob = expedient.rpaJob ?? null;
  const canRetryRpa =
    role === "ADMINISTRADOR" &&
    rpaJob !== null &&
    (rpaJob.status === "FAILED" || rpaJob.status === "UNCERTAIN");

  const handleConfirmRetry = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!rpaJob) {
      return;
    }
    setRetryError(null);
    setRetrySuccess(null);

    const parsed = rpaRetryRequestSchema.safeParse({ reason: retryReason.trim() });
    if (!parsed.success) {
      setRetryError(parsed.error.issues[0]?.message ?? "Indica el motivo del reintento.");
      return;
    }

    const ifMatch = buildStrongEtag(rpaJob.version);
    const idempotencyKey = pendingKeyRef.current ?? generateClientIdempotencyKey();
    pendingKeyRef.current = idempotencyKey;

    try {
      const updated = await retryMutation.mutateAsync({
        jobId: rpaJob.id,
        payload: parsed.data,
        ifMatch,
        idempotencyKey,
      });
      pendingKeyRef.current = null;
      setRetryOpen(false);
      setRetryReason("");
      setRetrySuccess(
        `Tarea RPA reencolada correctamente (estado ${updated.data.status} · versión v${updated.data.version}).`,
      );
      onRefreshExpedient();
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
        onRefreshExpedient();
      }
    }
  };

  return (
    <div className="space-y-6">
      {/* RPA Registration Status Card */}
      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1">
            <CardTitle className="flex items-center gap-2 text-base">
              <Bot className="size-4 text-brand-700" aria-hidden="true" />
              Estado de registro automatizado (RPA atendido)
            </CardTitle>
            <CardDescription>
              Aprobado y Registrado son estados separados (RN-017 / RN-018). Un fallo de registro
              conserva la aprobación humana en el historial.
            </CardDescription>
          </div>

          {canRetryRpa ? (
            <Button
              type="button"
              size="sm"
              onClick={() => {
                setRetryError(null);
                setRetryOpen(true);
              }}
            >
              <RotateCcw className="size-3.5" aria-hidden="true" />
              Reintentar tarea RPA
            </Button>
          ) : null}
        </CardHeader>

        <CardContent className="space-y-4">
          {retrySuccess ? (
            <Alert variant="success" role="status">
              <CheckCircle2 className="size-4" aria-hidden="true" />
              <AlertTitle>Reintento autorizado</AlertTitle>
              <AlertDescription className="text-xs">{retrySuccess}</AlertDescription>
            </Alert>
          ) : null}

          {!rpaJob ? (
            <div className="rounded-md border border-hairline bg-surface-subtle p-4 text-xs text-ink-secondary space-y-1">
              <p className="font-semibold text-ink">Sin tarea de registro RPA creada</p>
              <p>
                La tarea RPA se genera atómicamente al aprobar el expediente en el servidor (D02 /
                RN-015). Estado actual: <StatusBadge state={expedient.state} />
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
                  <p className="font-mono text-[11px] uppercase text-ink-muted">
                    Estado expediente
                  </p>
                  <StatusBadge state={expedient.state} />
                </div>

                <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
                  <p className="font-mono text-[11px] uppercase text-ink-muted">Estado tarea RPA</p>
                  <Badge
                    variant={
                      rpaJob.status === "SUCCEEDED"
                        ? "success"
                        : rpaJob.status === "FAILED" || rpaJob.status === "UNCERTAIN"
                          ? "destructive"
                          : "default"
                    }
                  >
                    {RPA_STATUS_LABELS[rpaJob.status]}
                  </Badge>
                </div>

                <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
                  <p className="font-mono text-[11px] uppercase text-ink-muted">
                    Código externo (Portal legacy)
                  </p>
                  <p className="font-mono text-sm font-semibold text-ink">
                    {rpaJob.externalCode ?? "Pendiente de confirmación"}
                  </p>
                </div>

                <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
                  <p className="font-mono text-[11px] uppercase text-ink-muted">Tarea / Versión</p>
                  <p className="font-mono text-xs text-ink">{rpaJob.id.slice(0, 8)}…</p>
                  <p className="font-mono text-[11px] text-ink-muted">
                    ETag {buildStrongEtag(rpaJob.version)}
                  </p>
                </div>
              </div>

              {rpaJob.status === "UNCERTAIN" ? (
                <Alert variant="warning">
                  <AlertTriangle className="size-4" aria-hidden="true" />
                  <AlertTitle>Resultado incierto — conciliación requerida (RN-016)</AlertTitle>
                  <AlertDescription className="text-xs">
                    El reintento autorizado reclamará esta tarea en modo{" "}
                    <code className="font-mono">RECONCILE</code> para verificar en el portal legacy
                    si ya existe registro antes de insertar uno nuevo.
                  </AlertDescription>
                </Alert>
              ) : null}

              {rpaJob.status === "FAILED" || rpaJob.status === "UNCERTAIN" ? (
                role !== "ADMINISTRADOR" ? (
                  <p className="text-xs text-ink-muted">
                    Solo un administrador autorizado puede reencolar la tarea RPA. Tu aprobación
                    administrativa permanece intacta.
                  </p>
                ) : null
              ) : null}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Notifications Status Card (E05) */}
      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1">
            <CardTitle className="flex items-center gap-2 text-base">
              <Mail className="size-4 text-brand-700" aria-hidden="true" />
              Notificaciones por correo (n8n + Resend · E05)
            </CardTitle>
            <CardDescription>
              El estado del correo es independiente del estado administrativo del expediente (RN-019
              / D16). Un error de envío nunca revierte una observación, rechazo ni registro.
            </CardDescription>
          </div>

          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={notificationsQuery.isFetching}
            onClick={() => void notificationsQuery.refetch()}
          >
            <RefreshCw
              className={`size-3.5 ${notificationsQuery.isFetching ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Actualizar
          </Button>
        </CardHeader>

        <CardContent>
          {notificationsQuery.isLoading ? (
            <LoadingState label="Consultando historial de notificaciones..." />
          ) : notificationsQuery.isError ? (
            <ErrorState
              error={notificationsQuery.error}
              message={mapReviewApiError(notificationsQuery.error, "notifications").message}
              onRetry={() => void notificationsQuery.refetch()}
            />
          ) : (notificationsQuery.data?.items.length ?? 0) === 0 ? (
            <EmptyState
              title="Sin notificaciones generadas"
              description="Las notificaciones se crean automáticamente al observar (WF-01), rechazar (WF-02) o confirmar el registro RPA (WF-03)."
            />
          ) : (
            <div className="overflow-x-auto rounded-md border border-hairline">
              <table className="w-full border-collapse text-left text-xs">
                <thead className="bg-surface-subtle text-ink-muted">
                  <tr className="border-b border-hairline">
                    <th className="px-3 py-2 font-semibold">Workflow</th>
                    <th className="px-3 py-2 font-semibold">Estado de envío</th>
                    <th className="px-3 py-2 font-semibold">Creada (Lima)</th>
                    <th className="px-3 py-2 font-semibold">Actualizada (Lima)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-hairline-subtle">
                  {notificationsQuery.data?.items.map((item) => (
                    <tr key={item.id}>
                      <td className="px-3 py-2.5 font-medium text-ink">
                        {NOTIFICATION_WORKFLOW_LABELS[item.workflow]}
                      </td>
                      <td className="px-3 py-2.5">
                        <Badge
                          variant={
                            item.status === "ACCEPTED"
                              ? "success"
                              : item.status === "FAILED" || item.status === "UNCERTAIN"
                                ? "destructive"
                                : "secondary"
                          }
                        >
                          {NOTIFICATION_STATUS_LABELS[item.status]}
                        </Badge>
                      </td>
                      <td className="px-3 py-2.5 font-mono text-ink-secondary tabular-nums">
                        {formatLimaDateTime(item.createdAt)}
                      </td>
                      <td className="px-3 py-2.5 font-mono text-ink-secondary tabular-nums">
                        {formatLimaDateTime(item.updatedAt)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Admin RPA Retry Dialog */}
      <Dialog open={retryOpen} onOpenChange={setRetryOpen}>
        <DialogContent>
          <form onSubmit={(e) => void handleConfirmRetry(e)} className="space-y-4">
            <DialogHeader>
              <DialogTitle>Reintentar registro RPA ({expedient.code})</DialogTitle>
              <DialogDescription>
                {rpaJob?.status === "UNCERTAIN"
                  ? "La tarea está en estado UNCERTAIN. Se reencolará en modo RECONCILE para verificar en el portal antes de escribir."
                  : "Se reencolará la misma tarea RPA en estado PENDING conservando el historial previo."}
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-1.5">
              <Label htmlFor="rpa-retry-reason">Motivo administrativo del reintento</Label>
              <Input
                id="rpa-retry-reason"
                value={retryReason}
                onChange={(e) => setRetryReason(e.target.value)}
                placeholder="Ej. Portal legacy operativo; operador UiPath disponible para conciliación"
              />
            </div>

            {retryError ? (
              <Alert variant="destructive" role="alert">
                <AlertCircle className="size-4" aria-hidden="true" />
                <AlertDescription className="text-xs">{retryError}</AlertDescription>
              </Alert>
            ) : null}

            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setRetryOpen(false)}>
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
    </div>
  );
}
