import { AlertOctagon, RefreshCw, ShieldAlert } from "lucide-react";
import { getUserFriendlyErrorMessage, isApiError } from "@/api/errors";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface ErrorStateProps {
  title?: string;
  message?: string;
  error?: unknown;
  statusCode?: number;
  correlationId?: string | null;
  onRetry?: () => void;
  retryLabel?: string;
  className?: string;
}

export function ErrorState({
  title,
  message,
  error,
  statusCode,
  correlationId,
  onRetry,
  retryLabel = "Reintentar",
  className,
}: ErrorStateProps) {
  const resolvedStatus = statusCode ?? (isApiError(error) ? error.status : undefined);
  const resolvedCode = isApiError(error) ? error.code : undefined;
  const resolvedCorrelation = correlationId ?? (isApiError(error) ? error.correlationId : null);
  const resolvedMessage =
    message ?? (error ? getUserFriendlyErrorMessage(error) : "No se pudo completar la operación.");
  const isForbidden = resolvedStatus === 403;
  const resolvedTitle =
    title ??
    (isForbidden
      ? "Acceso denegado por matriz de autorización"
      : resolvedStatus === 412
        ? "Conflicto de concurrencia optimista (ETag obsoleto)"
        : "No fue posible cargar esta vista");

  const Icon = isForbidden ? ShieldAlert : AlertOctagon;

  return (
    <div
      role="alert"
      className={cn(
        "rounded-lg border px-5 py-5",
        isForbidden
          ? "border-amber-300 bg-amber-50/80 text-amber-950"
          : "border-red-200 bg-red-50/80 text-red-950",
        className,
      )}
    >
      <div className="flex items-start gap-3.5">
        <div
          className={cn(
            "mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-md border",
            isForbidden
              ? "border-amber-300 bg-amber-100 text-amber-800"
              : "border-red-200 bg-red-100 text-red-800",
          )}
        >
          <Icon className="size-4" aria-hidden="true" />
        </div>
        <div className="min-w-0 flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-display text-sm font-semibold">{resolvedTitle}</h3>
            {resolvedStatus ? (
              <span className="rounded bg-white/80 px-1.5 py-0.5 font-mono text-[11px] font-medium border border-current/20">
                HTTP {resolvedStatus}
              </span>
            ) : null}
            {resolvedCode ? (
              <span className="rounded bg-white/80 px-1.5 py-0.5 font-mono text-[11px] border border-current/20">
                {resolvedCode}
              </span>
            ) : null}
          </div>
          <p className="text-sm leading-relaxed opacity-90">{resolvedMessage}</p>
          {resolvedCorrelation ? (
            <p className="font-mono text-xs opacity-75">
              correlationId: <span>{resolvedCorrelation}</span>
            </p>
          ) : null}
          {onRetry ? (
            <div className="pt-1">
              <Button variant="outline" size="sm" onClick={onRetry}>
                <RefreshCw className="size-3.5" aria-hidden="true" />
                {retryLabel}
              </Button>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
