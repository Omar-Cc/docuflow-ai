import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Info,
  RefreshCw,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { ValidationSnapshot } from "@/types/contracts";
import {
  FINDING_OUTCOME_LABELS,
  FINDING_SEVERITY_LABELS,
  getRuleDisplayName,
  isBlockingFinding,
} from "./constants";
import { mapReviewApiError } from "./errors";

export interface ValidationFindingsPanelProps {
  snapshot: ValidationSnapshot | null;
  isLoading: boolean;
  isFetching: boolean;
  error: unknown;
  onRefresh: () => void;
}

export function ValidationFindingsPanel({
  snapshot,
  isLoading,
  isFetching,
  error,
  onRefresh,
}: ValidationFindingsPanelProps) {
  if (isLoading) {
    return <LoadingState label="Consultando validaciones deterministas..." />;
  }

  if (error) {
    const mapped = mapReviewApiError(error, "validations");
    return (
      <ErrorState title={mapped.title} message={mapped.message} error={error} onRetry={onRefresh} />
    );
  }

  if (!snapshot || (!snapshot.runId && snapshot.findings.length === 0)) {
    return (
      <EmptyState
        title="Validaciones aún no disponibles"
        description="Las reglas de negocio se ejecutarán automáticamente al completarse el procesamiento IA de la revisión vigente."
        action={
          <Button type="button" variant="outline" size="sm" onClick={onRefresh}>
            <RefreshCw className="size-3.5" aria-hidden="true" />
            Volver a consultar
          </Button>
        }
      />
    );
  }

  const blockingFindings = snapshot.findings.filter(isBlockingFinding);
  const warningFindings = snapshot.findings.filter(
    (f) => f.severity === "WARN" && f.outcome !== "PASS" && f.outcome !== "NOT_APPLICABLE",
  );
  const passedFindings = snapshot.findings.filter((f) => f.outcome === "PASS");

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <CardTitle className="flex items-center gap-2 text-base">
              <ShieldAlert className="size-4 text-brand-700" aria-hidden="true" />
              Validaciones e inconsistencias (motor determinista)
            </CardTitle>
            <Badge variant={snapshot.status === "READY" ? "success" : "warning"}>
              {snapshot.status === "READY" ? "Corrida vigente (READY)" : "Pendiente (NOT_READY)"}
            </Badge>
          </div>
          <CardDescription>
            Secuencia efectiva <span className="font-mono">inputSeq={snapshot.inputSeq}</span> ·
            Versión <span className="font-mono">v{snapshot.version}</span> · {passedFindings.length}{" "}
            conformes · {blockingFindings.length} bloqueantes · {warningFindings.length} alertas
          </CardDescription>
        </div>

        <Button type="button" variant="outline" size="sm" disabled={isFetching} onClick={onRefresh}>
          <RefreshCw
            className={`size-3.5 ${isFetching ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          Reconsultar
        </Button>
      </CardHeader>

      <CardContent className="space-y-4">
        {blockingFindings.length > 0 ? (
          <Alert variant="destructive" role="alert">
            <XCircle className="size-4" aria-hidden="true" />
            <AlertTitle>
              {blockingFindings.length}{" "}
              {blockingFindings.length === 1
                ? "hallazgo bloqueante impide aprobar (RN-011)"
                : "hallazgos bloqueantes impiden aprobar (RN-011)"}
            </AlertTitle>
            <AlertDescription className="text-xs">
              Corrige los campos sustentados en los originales para revalidar, o emite una decisión
              de <strong>Observar</strong> o <strong>Rechazar</strong> con motivo explícito.
            </AlertDescription>
          </Alert>
        ) : snapshot.status === "READY" ? (
          <Alert variant="success" role="status">
            <CheckCircle2 className="size-4" aria-hidden="true" />
            <AlertTitle>Sin incumplimientos obligatorios bloqueantes</AlertTitle>
            <AlertDescription className="text-xs">
              Todas las reglas obligatorias de esta corrida se encuentran conformes. El servidor
              revalidará la vigencia y el estado final al momento de emitir la decisión.
            </AlertDescription>
          </Alert>
        ) : (
          <Alert variant="warning">
            <Clock className="size-4" aria-hidden="true" />
            <AlertTitle>Validación no lista para aprobación</AlertTitle>
            <AlertDescription className="text-xs">
              El estado actual de la corrida es <span className="font-mono">{snapshot.status}</span>
              . Espera a que finalice el procesamiento o la revalidación.
            </AlertDescription>
          </Alert>
        )}

        {warningFindings.length > 0 ? (
          <Alert variant="warning">
            <AlertTriangle className="size-4" aria-hidden="true" />
            <AlertTitle>Alerta de revisión humana ({warningFindings.length})</AlertTitle>
            <AlertDescription className="text-xs">
              Las alertas de duplicidad (<span className="font-mono">RN-R06</span>) no bloquean
              automáticamente la aprobación, pero requieren registrar una nota humana de revisión en
              la decisión.
            </AlertDescription>
          </Alert>
        ) : null}

        {snapshot.findings.length === 0 ? (
          <p className="text-sm text-ink-muted">No se registraron hallazgos en esta corrida.</p>
        ) : (
          <ul className="divide-y divide-hairline-subtle rounded-md border border-hairline">
            {snapshot.findings.map((finding, idx) => {
              const blocking = isBlockingFinding(finding);
              const isWarn = finding.severity === "WARN" && finding.outcome !== "PASS";
              return (
                <li
                  key={`${finding.ruleId}-${finding.subjectKey}-${idx}`}
                  className={`p-3.5 space-y-1.5 ${
                    blocking ? "bg-red-50/50" : isWarn ? "bg-amber-50/50" : "bg-surface"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="outline" className="font-mono text-[11px]">
                        {finding.ruleId}
                      </Badge>
                      <span className="text-sm font-medium text-ink">
                        {getRuleDisplayName(finding.ruleId)}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge
                        variant={
                          finding.outcome === "PASS"
                            ? "success"
                            : finding.outcome === "FAIL"
                              ? "destructive"
                              : finding.outcome === "PENDING"
                                ? "warning"
                                : "secondary"
                        }
                      >
                        {FINDING_OUTCOME_LABELS[finding.outcome]}
                      </Badge>
                      <Badge
                        variant={
                          finding.severity === "BLOCK" || finding.severity === "ERR"
                            ? "destructive"
                            : finding.severity === "WARN" || finding.severity === "PEND"
                              ? "warning"
                              : "secondary"
                        }
                        className="text-[11px]"
                      >
                        {FINDING_SEVERITY_LABELS[finding.severity]}
                      </Badge>
                    </div>
                  </div>
                  <p className="text-xs text-ink-secondary leading-relaxed">{finding.message}</p>
                  <p className="flex items-center gap-1 font-mono text-[11px] text-ink-muted">
                    <Info className="size-3 shrink-0" aria-hidden="true" />
                    Sujeto: {finding.subjectKey}
                  </p>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
