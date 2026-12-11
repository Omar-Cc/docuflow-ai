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
  const { data, isError } = useQuery({
    queryKey: queryKeys.expedients.evaluationWorkload(actorId),
    enabled: !dismissed,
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

  const summary: string[] = [];
  if (data && !dismissed && !isError) {
    if (data.pending > 0) {
      summary.push(
        data.pending === 1
          ? "1 solicitud pendiente de revisión"
          : `${data.pending} solicitudes pendientes de revisión`,
      );
    }
    if (data.inProgress > 0) {
      summary.push(
        data.inProgress === 1
          ? "1 solicitud en proceso"
          : `${data.inProgress} solicitudes en proceso`,
      );
    }
  }
  const message = summary.join(" · ");
  const hasPendingReview = (data?.pending ?? 0) > 0;

  return (
    <>
      <p role="status" aria-atomic="true" className="sr-only">
        {message}
      </p>
      {message ? (
        <section
          aria-label="Aviso de solicitudes asignadas"
          className="df-enter mb-6 flex flex-wrap items-center gap-3 rounded-2xl border border-brand-200 bg-brand-50 px-4 py-3.5 sm:gap-4 sm:px-5"
        >
          <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-surface text-brand-700">
            <Bell className="size-5" aria-hidden="true" />
          </span>
          <p className="min-w-0 flex-1 text-sm leading-relaxed font-semibold text-brand-900">
            {message}
          </p>
          <div className="ml-auto flex items-center gap-2">
            <Button asChild size="sm" variant="outline">
              <Link to={hasPendingReview ? "/review" : "/expedients"}>
                {hasPendingReview ? "Ir al centro de revisión" : "Ver expedientes"}
              </Link>
            </Button>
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
      ) : null}
    </>
  );
}
