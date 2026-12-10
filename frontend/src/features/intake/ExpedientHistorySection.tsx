import * as React from "react";
import { ChevronLeft, ChevronRight, Clock } from "lucide-react";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatLimaDateTime } from "@/lib/formatters";
import { getHistoryEventLabel, HISTORY_ACTOR_LABELS } from "./constants";
import { mapIntakeApiError } from "./errors";
import { useExpedientHistoryQuery } from "./hooks";

export interface ExpedientHistorySectionProps {
  expedientId: string;
}

export function ExpedientHistorySection({ expedientId }: ExpedientHistorySectionProps) {
  const [cursorStack, setCursorStack] = React.useState<(string | undefined)[]>([undefined]);
  const currentCursor = cursorStack[cursorStack.length - 1];

  const historyQuery = useExpedientHistoryQuery(expedientId, {
    cursor: currentCursor,
    limit: 25,
  });

  const items = historyQuery.data?.items ?? [];
  const nextCursor = historyQuery.data?.nextCursor ?? null;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Clock className="size-4 text-brand-700" aria-hidden="true" />
          Historial de eventos del expediente
        </CardTitle>
        <CardDescription>
          Registro cronológico real de transiciones y eventos autorizados para tu perfil (hora local
          de Lima).
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {historyQuery.isLoading ? (
          <LoadingState label="Cargando historial del expediente..." />
        ) : historyQuery.isError ? (
          <ErrorState
            error={historyQuery.error}
            message={mapIntakeApiError(historyQuery.error, "history").message}
            onRetry={() => void historyQuery.refetch()}
          />
        ) : items.length === 0 ? (
          <EmptyState
            title="Sin eventos registrados"
            description="Aún no existen eventos en el historial de este expediente."
          />
        ) : (
          <>
            <ol className="space-y-4 border-l-2 border-hairline pl-4">
              {items.map((event, index) => (
                <li key={`${event.eventType}-${event.at}-${index}`} className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-ink">
                      {getHistoryEventLabel(event.eventType)}
                    </span>
                    <Badge variant="secondary" className="text-[11px]">
                      {HISTORY_ACTOR_LABELS[event.actorKind]}
                    </Badge>
                    <span className="font-mono text-xs text-ink-muted tabular-nums">
                      {formatLimaDateTime(event.at)}
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 text-xs text-ink-secondary">
                    {event.fromState ? (
                      <StatusBadge state={event.fromState} />
                    ) : (
                      <span className="rounded border border-hairline bg-surface-subtle px-2 py-0.5 text-[11px] text-ink-muted">
                        Inicio
                      </span>
                    )}
                    <span aria-hidden="true">→</span>
                    {event.toState ? (
                      <StatusBadge state={event.toState} />
                    ) : (
                      <span className="text-ink-muted">Sin cambio de estado</span>
                    )}
                  </div>

                  {event.reason ? (
                    <p className="rounded bg-surface-subtle px-3 py-1.5 text-xs text-ink-secondary">
                      Motivo: {event.reason}
                    </p>
                  ) : null}
                </li>
              ))}
            </ol>

            {cursorStack.length > 1 || nextCursor ? (
              <div className="flex items-center justify-between border-t border-hairline-subtle pt-3">
                <span className="text-xs text-ink-muted">Página {cursorStack.length}</span>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={cursorStack.length <= 1}
                    onClick={() => setCursorStack((stack) => stack.slice(0, -1))}
                  >
                    <ChevronLeft className="size-3.5" aria-hidden="true" />
                    Anterior
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={!nextCursor}
                    onClick={() => {
                      if (nextCursor) {
                        setCursorStack((stack) => [...stack, nextCursor]);
                      }
                    }}
                  >
                    Siguiente
                    <ChevronRight className="size-3.5" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            ) : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}
