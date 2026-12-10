import * as React from "react";
import { AlertCircle, CheckCircle2, Cpu, Loader2, Play, RefreshCw } from "lucide-react";
import { StatusBadge } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { generateClientIdempotencyKey } from "@/features/intake/idempotency";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import type { Expedient, HumanRole, ProcessingView } from "@/types/contracts";
import { isProcessingActiveState, PROCESSING_STATUS_LABELS } from "./constants";
import { mapReviewApiError } from "./errors";
import { useRequestProcessingMutation } from "./hooks";

export interface ProcessingStatusPanelProps {
  expedient: Expedient;
  currentEtag: string | null;
  role: HumanRole;
  processing: ProcessingView | null;
  isLoading: boolean;
  isFetching: boolean;
  error: unknown;
  onRefresh: () => void;
}

export function ProcessingStatusPanel({
  expedient,
  currentEtag,
  role,
  processing,
  isLoading,
  isFetching,
  error,
  onRefresh,
}: ProcessingStatusPanelProps) {
  const processMutation = useRequestProcessingMutation(expedient.id);
  const [actionMessage, setActionMessage] = React.useState<string | null>(null);
  const [actionError, setActionError] = React.useState<string | null>(null);
  const pendingKeyRef = React.useRef<string | null>(null);

  const isPolling =
    !error && isProcessingActiveState(processing?.state ?? expedient.state, processing?.status);

  const canAdminProcess =
    role === "ADMINISTRADOR" &&
    (expedient.state === "PRESENTADO" ||
      expedient.state === "EN_PROCESAMIENTO_IA" ||
      Boolean(processing?.recoverable));

  const handleRequestProcessing = async () => {
    setActionError(null);
    setActionMessage(null);
    const ifMatch = currentEtag ?? buildStrongEtag(processing?.version ?? expedient.version);
    const idempotencyKey = pendingKeyRef.current ?? generateClientIdempotencyKey();
    pendingKeyRef.current = idempotencyKey;

    try {
      const result = await processMutation.mutateAsync({ ifMatch, idempotencyKey });
      pendingKeyRef.current = null;
      setActionMessage(
        `Procesamiento solicitado correctamente (${PROCESSING_STATUS_LABELS[result.data.status]} · versión v${result.data.version}).`,
      );
      onRefresh();
    } catch (err) {
      const mapped = mapReviewApiError(err, "process");
      if (!mapped.canSafeRetry) {
        pendingKeyRef.current = null;
      }
      setActionError(
        mapped.correlationId
          ? `${mapped.title}: ${mapped.message} (Ref: ${mapped.correlationId})`
          : `${mapped.title}: ${mapped.message}`,
      );
      if (mapped.requiresReload) {
        onRefresh();
      }
    }
  };

  const mappedError = error ? mapReviewApiError(error, "processing") : null;

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <CardTitle className="flex items-center gap-2 text-base">
            <Cpu className="size-4 text-brand-700" aria-hidden="true" />
            Estado de procesamiento IA
          </CardTitle>
          <CardDescription>
            Seguimiento del trabajo persistente de clasificación, extracción estructurada y
            validación determinista.
          </CardDescription>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          {isPolling ? (
            <Badge variant="default" className="gap-1.5">
              <Loader2 className="size-3 animate-spin" aria-hidden="true" />
              Actualización automática activa
            </Badge>
          ) : null}
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={isFetching}
            onClick={onRefresh}
          >
            <RefreshCw
              className={`size-3.5 ${isFetching ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Consultar estado
          </Button>
          {canAdminProcess ? (
            <Button
              type="button"
              size="sm"
              disabled={processMutation.isPending}
              onClick={() => void handleRequestProcessing()}
            >
              {processMutation.isPending ? (
                <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <Play className="size-3.5" aria-hidden="true" />
              )}
              {processing?.status === "FAILED"
                ? "Reintentar procesamiento IA"
                : "Iniciar procesamiento IA"}
            </Button>
          ) : null}
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {actionMessage ? (
          <Alert variant="success" role="status">
            <CheckCircle2 className="size-4" aria-hidden="true" />
            <AlertTitle>Solicitud aceptada</AlertTitle>
            <AlertDescription className="text-xs">{actionMessage}</AlertDescription>
          </Alert>
        ) : null}

        {actionError ? (
          <Alert variant="destructive" role="alert">
            <AlertCircle className="size-4" aria-hidden="true" />
            <AlertTitle>No se pudo iniciar/reintentar el procesamiento</AlertTitle>
            <AlertDescription className="text-xs">{actionError}</AlertDescription>
          </Alert>
        ) : null}

        {isLoading ? (
          <div className="flex items-center gap-2 text-sm text-ink-secondary" role="status">
            <Loader2 className="size-4 animate-spin text-brand-700" aria-hidden="true" />
            Consultando estado del trabajo IA...
          </div>
        ) : mappedError ? (
          <Alert
            variant={mappedError.isEndpointUnavailable ? "warning" : "destructive"}
            role="alert"
          >
            <AlertCircle className="size-4" aria-hidden="true" />
            <AlertTitle>{mappedError.title}</AlertTitle>
            <AlertDescription className="text-xs space-y-1">
              <p>{mappedError.message}</p>
              {mappedError.correlationId ? (
                <p className="font-mono opacity-80">Ref: {mappedError.correlationId}</p>
              ) : null}
            </AlertDescription>
          </Alert>
        ) : processing ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
              <p className="font-mono text-[11px] uppercase text-ink-muted">Estado público</p>
              <StatusBadge state={processing.state} />
            </div>

            <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
              <p className="font-mono text-[11px] uppercase text-ink-muted">Trabajo IA</p>
              <div>
                {processing.status ? (
                  <Badge
                    variant={
                      processing.status === "SUCCEEDED"
                        ? "success"
                        : processing.status === "FAILED"
                          ? "destructive"
                          : "default"
                    }
                  >
                    {PROCESSING_STATUS_LABELS[processing.status]}
                  </Badge>
                ) : (
                  <span className="text-xs text-ink-muted">Sin trabajo iniciado</span>
                )}
              </div>
            </div>

            <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
              <p className="font-mono text-[11px] uppercase text-ink-muted">Revisión / Trabajo</p>
              <p
                className="font-mono text-xs text-ink truncate"
                title={processing.revisionId ?? "—"}
              >
                Rev: {processing.revisionId ? processing.revisionId.slice(0, 8) : "—"}
              </p>
              <p
                className="font-mono text-[11px] text-ink-muted truncate"
                title={processing.jobId ?? "—"}
              >
                Job: {processing.jobId ? processing.jobId.slice(0, 8) : "—"}
              </p>
            </div>

            <div className="rounded-md border border-hairline bg-surface-subtle p-3 space-y-1">
              <p className="font-mono text-[11px] uppercase text-ink-muted">Última actualización</p>
              <p className="font-mono text-xs text-ink tabular-nums">
                {formatLimaDateTime(processing.updatedAt)}
              </p>
              <p className="font-mono text-[11px] text-ink-muted">Versión v{processing.version}</p>
            </div>
          </div>
        ) : (
          <p className="text-sm text-ink-secondary">
            El expediente aún no ha sido presentado para procesamiento IA.
          </p>
        )}

        {processing?.status === "FAILED" ? (
          <Alert variant="destructive" role="alert">
            <AlertCircle className="size-4" aria-hidden="true" />
            <AlertTitle>
              Fallo en el procesamiento IA{" "}
              {processing.recoverable ? "(recuperable)" : "(requiere revisión)"}
            </AlertTitle>
            <AlertDescription className="text-xs">
              {role === "ADMINISTRADOR"
                ? "Puedes solicitar un nuevo intento controlado usando el botón «Reintentar procesamiento IA». El historial previo de intentos se conserva íntegro."
                : "El estado público del expediente se mantiene protegido. Un administrador autorizado puede solicitar el reintento del trabajo IA."}
            </AlertDescription>
          </Alert>
        ) : null}
      </CardContent>
    </Card>
  );
}
