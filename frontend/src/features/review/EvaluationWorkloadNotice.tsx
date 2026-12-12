import * as React from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { Bell, X } from "lucide-react";
import type { DocuFlowApiClient } from "@/api";
import { queryKeys } from "@/api/query-keys";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/features/identity/auth-context";
import type { PublicState } from "@/types/contracts";

async function listExpedientIds(
  apiClient: DocuFlowApiClient,
  state: PublicState,
  signal: AbortSignal,
): Promise<Set<string>> {
  const ids = new Set<string>();
  let cursor: string | undefined;

  do {
    const { data } = await apiClient.listExpedients({ state, limit: 100, cursor }, { signal });
    for (const item of data.items) {
      ids.add(item.id);
    }
    cursor = data.nextCursor ?? undefined;
  } while (cursor);

  return ids;
}

export function EvaluationWorkloadNotice({ actorId }: { actorId: string }) {
  const { apiClient } = useAuth();
  const [dismissed, setDismissed] = React.useState(false);
  const { data, isError, isFetching, refetch } = useQuery({
    queryKey: queryKeys.expedients.evaluationWorkload(actorId),
    enabled: !dismissed,
    refetchInterval: 30_000,
    refetchOnWindowFocus: true,
    queryFn: async ({ signal }) => {
      const [pendingIds, submittedIds, processingIds] = await Promise.all([
        listExpedientIds(apiClient, "EN_EVALUACION", signal),
        listExpedientIds(apiClient, "PRESENTADO", signal),
        listExpedientIds(apiClient, "EN_PROCESAMIENTO_IA", signal),
      ]);

      // An expedient can advance while the three filtered lists are being read.
      const inProgressIds = new Set([...submittedIds, ...processingIds]);
      for (const id of pendingIds) {
        inProgressIds.delete(id);
      }
      return { pending: pendingIds.size, inProgress: inProgressIds.size };
    },
  });

  if (dismissed) {
    return null;
  }

  let message = "Consultando tus expedientes asignados…";
  if (isError) {
    message = "No se pudo actualizar el conteo de tus expedientes asignados.";
  } else if (data) {
    const pending =
      data.pending === 1
        ? "1 solicitud pendiente de revisión"
        : `${data.pending} solicitudes pendientes de revisión`;
    const inProgress =
      data.inProgress === 1
        ? "1 solicitud en proceso"
        : `${data.inProgress} solicitudes en proceso`;
    message = `${pending} · ${inProgress}`;
  }

  const hasPendingReview = (data?.pending ?? 0) > 0;

  return (
    <section
      aria-label="Aviso de solicitudes asignadas"
      className="df-enter mb-6 flex flex-wrap items-center gap-3 rounded-2xl border border-brand-200 bg-brand-50 px-4 py-4 sm:gap-4 sm:px-5"
    >
      <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-surface text-brand-700">
        <Bell className="size-5" aria-hidden="true" />
      </span>
      <div className="min-w-40 flex-1 space-y-0.5">
        <h2 className="text-sm font-semibold text-brand-900">Solicitudes asignadas</h2>
        <p role="status" aria-atomic="true" className="text-sm leading-relaxed text-ink-secondary">
          {message}
        </p>
      </div>
      <div className="ml-auto flex items-center gap-2">
        {isError ? (
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={isFetching}
            onClick={() => void refetch()}
          >
            Reintentar consulta
          </Button>
        ) : (
          <Button asChild size="sm" variant="outline">
            <Link to={hasPendingReview ? "/review" : "/expedients"}>
              {hasPendingReview ? "Ir al centro de revisión" : "Ver expedientes"}
            </Link>
          </Button>
        )}
        <Button
          type="button"
          size="icon"
          variant="ghost"
          aria-label="Cerrar aviso de solicitudes"
          onClick={() => setDismissed(true)}
        >
          <X className="size-4" aria-hidden="true" />
        </Button>
      </div>
    </section>
  );
}
