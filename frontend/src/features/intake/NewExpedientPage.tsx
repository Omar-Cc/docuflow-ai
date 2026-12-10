import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, useNavigate } from "@tanstack/react-router";
import { useForm, useWatch } from "react-hook-form";
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  FileCheck2,
  FilePlus2,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { EmptyState, ErrorState, LoadingState, PageHeader, RoleGuard } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Form, FormField, FormItem, FormMessage } from "@/components/ui/form";
import { cn } from "@/lib/utils";
import { createExpedientRequestSchema } from "@/schemas/contracts";
import type { CreateExpedientRequest, Procedure, ProcedureCode } from "@/types/contracts";
import { DOCUMENT_SLOT_METADATA, PROCEDURE_METADATA } from "./constants";
import { setCreatedDraftNotice } from "./draft-notice";
import { mapIntakeApiError } from "./errors";
import { useCreateExpedientMutation, useProceduresQuery } from "./hooks";
import { generateClientIdempotencyKey } from "./idempotency";

export function NewExpedientPage() {
  return (
    <RoleGuard allowedRoles={["SOLICITANTE"]} resourceLabel="Creación de nuevas solicitudes">
      <NewExpedientContent />
    </RoleGuard>
  );
}

function NewExpedientContent() {
  const navigate = useNavigate();
  const proceduresQuery = useProceduresQuery();
  const createMutation = useCreateExpedientMutation();

  const submittingLockRef = React.useRef(false);
  const intentRef = React.useRef<{ procedureCode: ProcedureCode; key: string } | null>(null);

  const form = useForm<CreateExpedientRequest>({
    resolver: zodResolver(createExpedientRequestSchema),
    defaultValues: {
      procedureCode: undefined,
    },
  });

  const selectedCode = useWatch({
    control: form.control,
    name: "procedureCode",
  });

  // Keep logical intention key bound to the selected procedure code:
  // same procedure retry -> preserves key; changing procedure -> generates fresh key.
  const ensureIntentKey = React.useCallback((code: ProcedureCode, forceNew = false): string => {
    if (!forceNew && intentRef.current && intentRef.current.procedureCode === code) {
      return intentRef.current.key;
    }
    const nextKey = generateClientIdempotencyKey();
    intentRef.current = { procedureCode: code, key: nextKey };
    return nextKey;
  }, []);

  const handleSelectProcedure = (code: ProcedureCode) => {
    if (createMutation.isPending) {
      return;
    }
    form.setValue("procedureCode", code, { shouldValidate: true, shouldDirty: true });
    if (intentRef.current?.procedureCode !== code) {
      intentRef.current = { procedureCode: code, key: generateClientIdempotencyKey() };
    }
    if (createMutation.isError) {
      createMutation.reset();
    }
  };

  const submitWithKey = async (values: CreateExpedientRequest, forceNewKey = false) => {
    if (submittingLockRef.current || createMutation.isPending) {
      return;
    }
    submittingLockRef.current = true;
    const idempotencyKey = ensureIntentKey(values.procedureCode, forceNewKey);

    try {
      const created = await createMutation.mutateAsync({
        payload: { procedureCode: values.procedureCode },
        idempotencyKey,
      });
      intentRef.current = null;
      setCreatedDraftNotice(created.data.id, {
        code: created.data.code,
        procedureCode: created.data.procedureCode,
      });
      await navigate({
        to: "/expedients/$expedientId",
        params: { expedientId: created.data.id },
      });
    } catch {
      // Error surfaced cleanly via createMutation.error
    } finally {
      submittingLockRef.current = false;
    }
  };

  const handleFormSubmit: React.FormEventHandler<HTMLFormElement> = (event) => {
    void form.handleSubmit(async (values) => {
      await submitWithKey(values, false);
    })(event);
  };

  const procedures: Procedure[] = proceduresQuery.data ?? [];
  const selectedProcedure = procedures.find((p) => p.code === selectedCode) ?? null;
  const creationError = createMutation.error
    ? mapIntakeApiError(createMutation.error, "create")
    : null;

  return (
    <div className="space-y-6">
      <div>
        <Button variant="ghost" size="sm" asChild className="-ml-2 mb-2">
          <Link to="/expedients">
            <ArrowLeft className="size-4" aria-hidden="true" />
            Volver a mis expedientes
          </Link>
        </Button>

        <PageHeader
          eyebrow="Ingreso de expedientes"
          title="Nueva solicitud de trámite"
          description="Selecciona el tipo de trámite del catálogo oficial para generar un expediente en estado Borrador y adjuntar sus documentos."
        />
      </div>

      {proceduresQuery.isLoading ? (
        <LoadingState label="Consultando catálogo oficial de trámites..." />
      ) : proceduresQuery.isError ? (
        <ErrorState
          title="No fue posible cargar el catálogo de trámites"
          error={proceduresQuery.error}
          message={mapIntakeApiError(proceduresQuery.error, "catalog").message}
          onRetry={() => void proceduresQuery.refetch()}
        />
      ) : procedures.length === 0 ? (
        <EmptyState
          title="No hay trámites habilitados en el catálogo"
          description="Actualmente no se encontraron tipos de trámite activos en el servidor. Intenta actualizar o contacta al administrador."
          action={
            <Button variant="outline" onClick={() => void proceduresQuery.refetch()}>
              <RefreshCw className="size-4" aria-hidden="true" />
              Actualizar catálogo
            </Button>
          }
        />
      ) : (
        <Form {...form}>
          <form onSubmit={handleFormSubmit} className="space-y-6" noValidate>
            <FormField
              control={form.control}
              name="procedureCode"
              render={() => (
                <FormItem>
                  <fieldset className="space-y-4">
                    <legend className="text-sm font-semibold text-ink">
                      1. Selecciona el tipo de trámite
                    </legend>

                    <div
                      role="radiogroup"
                      aria-label="Catálogo de trámites disponibles"
                      className="grid gap-4 md:grid-cols-2"
                    >
                      {procedures.map((procedure) => {
                        const isSelected = selectedCode === procedure.code;
                        const meta = PROCEDURE_METADATA[procedure.code];

                        return (
                          <button
                            key={procedure.code}
                            type="button"
                            role="radio"
                            aria-checked={isSelected}
                            disabled={createMutation.isPending}
                            onClick={() => handleSelectProcedure(procedure.code)}
                            className={cn(
                              "group flex flex-col justify-between rounded-lg border p-5 text-left transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-60",
                              isSelected
                                ? "border-brand-700 bg-brand-50/40 ring-1 ring-brand-700"
                                : "border-hairline bg-surface hover:border-brand-300 hover:bg-surface-subtle",
                            )}
                          >
                            <div className="space-y-3">
                              <div className="flex items-start justify-between gap-3">
                                <div className="space-y-1">
                                  <Badge
                                    variant={isSelected ? "default" : "outline"}
                                    className="font-mono"
                                  >
                                    {procedure.code}
                                  </Badge>
                                  <h2 className="font-display text-lg font-semibold text-ink">
                                    {procedure.name}
                                  </h2>
                                </div>
                                <span
                                  aria-hidden="true"
                                  className={cn(
                                    "mt-1 flex size-5 shrink-0 items-center justify-center rounded-full border",
                                    isSelected
                                      ? "border-brand-700 bg-brand-700 text-white"
                                      : "border-hairline-strong bg-surface",
                                  )}
                                >
                                  {isSelected ? <CheckCircle2 className="size-3.5" /> : null}
                                </span>
                              </div>

                              <p className="text-sm text-ink-secondary leading-relaxed">
                                {meta.description}
                              </p>

                              <div className="space-y-2 border-t border-hairline-subtle pt-3">
                                <p className="text-xs font-medium uppercase tracking-wider text-ink-muted">
                                  Documentos requeridos ({procedure.requiredDocuments.length})
                                </p>
                                <ul className="space-y-1.5">
                                  {procedure.requiredDocuments.map((docType) => {
                                    const slotMeta = DOCUMENT_SLOT_METADATA[docType];
                                    return (
                                      <li
                                        key={docType}
                                        className="flex items-start gap-2 text-xs text-ink-secondary"
                                      >
                                        <FileCheck2
                                          className="mt-0.5 size-3.5 shrink-0 text-brand-700"
                                          aria-hidden="true"
                                        />
                                        <span>
                                          <span className="font-mono font-semibold text-ink">
                                            {docType}
                                          </span>
                                          {" — "}
                                          {slotMeta.label}
                                        </span>
                                      </li>
                                    );
                                  })}
                                </ul>
                              </div>
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  </fieldset>
                  <FormMessage />
                </FormItem>
              )}
            />

            {selectedProcedure ? (
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">
                    2. Resumen del borrador a crear — {selectedProcedure.name}
                  </CardTitle>
                  <CardDescription>
                    El código público del expediente y su identificador interno serán generados por
                    el servidor al confirmar. Podrás guardar el borrador y retomar la carga de
                    documentos en cualquier momento.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="rounded-md border border-hairline-subtle bg-surface-subtle p-4 space-y-2">
                    <p className="text-xs font-medium uppercase tracking-wider text-ink-muted">
                      Checklist documental inicial ({selectedProcedure.requiredDocuments.length}{" "}
                      requisitos)
                    </p>
                    <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                      {selectedProcedure.requiredDocuments.map((docType) => {
                        const slotMeta = DOCUMENT_SLOT_METADATA[docType];
                        return (
                          <li
                            key={docType}
                            className="rounded border border-hairline bg-surface p-3 text-xs space-y-1"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-mono font-semibold text-brand-800">
                                {docType}
                              </span>
                              <Badge variant="outline" className="text-[10px]">
                                Pendiente
                              </Badge>
                            </div>
                            <p className="font-medium text-ink">{slotMeta.label}</p>
                            <p className="text-ink-muted leading-snug">{slotMeta.description}</p>
                          </li>
                        );
                      })}
                    </ul>
                  </div>

                  {creationError ? (
                    <Alert variant="destructive" role="alert">
                      <AlertCircle className="size-4" aria-hidden="true" />
                      <AlertTitle>{creationError.title}</AlertTitle>
                      <AlertDescription className="space-y-2">
                        <p>{creationError.message}</p>
                        {creationError.correlationId ? (
                          <p className="font-mono text-xs opacity-80">
                            Referencia: {creationError.correlationId}
                          </p>
                        ) : null}
                        <div className="flex flex-wrap gap-2 pt-1">
                          {creationError.canSafeRetry ? (
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              disabled={createMutation.isPending}
                              onClick={() => {
                                void submitWithKey(
                                  { procedureCode: selectedProcedure.code },
                                  false,
                                );
                              }}
                            >
                              <RefreshCw className="size-3.5" aria-hidden="true" />
                              Reintentar con la misma solicitud
                            </Button>
                          ) : null}
                          {creationError.isIdempotencyConflict ? (
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              disabled={createMutation.isPending}
                              onClick={() => {
                                void submitWithKey({ procedureCode: selectedProcedure.code }, true);
                              }}
                            >
                              <RefreshCw className="size-3.5" aria-hidden="true" />
                              Intentar como nueva solicitud
                            </Button>
                          ) : null}
                        </div>
                      </AlertDescription>
                    </Alert>
                  ) : null}

                  <div className="flex flex-wrap items-center justify-between gap-3 border-t border-hairline-subtle pt-4">
                    <p className="text-xs text-ink-muted">
                      El expediente se creará en estado <strong>Borrador</strong>. No se requiere
                      adjuntar archivos antes de crearlo.
                    </p>
                    <div className="flex items-center gap-2">
                      <Button variant="outline" type="button" asChild>
                        <Link to="/expedients">Cancelar</Link>
                      </Button>
                      <Button type="submit" disabled={!selectedCode || createMutation.isPending}>
                        {createMutation.isPending ? (
                          <>
                            <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                            Creando borrador...
                          </>
                        ) : (
                          <>
                            <FilePlus2 className="size-4" aria-hidden="true" />
                            Crear expediente en borrador
                          </>
                        )}
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ) : (
              <div className="rounded-md border border-dashed border-hairline-strong bg-surface-subtle px-5 py-4 text-sm text-ink-secondary">
                Selecciona uno de los trámites del catálogo superior para revisar sus requisitos y
                crear el expediente en borrador.
              </div>
            )}
          </form>
        </Form>
      )}
    </div>
  );
}
