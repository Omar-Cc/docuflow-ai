import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm, useWatch } from "react-hook-form";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Loader2,
  ShieldCheck,
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { generateClientIdempotencyKey } from "@/features/intake/idempotency";
import { buildStrongEtag } from "@/lib/formatters";
import { reviewRequestSchema } from "@/schemas/contracts";
import type {
  Expedient,
  HumanRole,
  ReviewDecision,
  ReviewRequest,
  ReviewResult,
  ValidationSnapshot,
} from "@/types/contracts";
import { PUBLIC_STATE_LABELS } from "@/types/contracts";
import { hasDuplicateAlert, isBlockingFinding } from "./constants";
import { mapReviewApiError } from "./errors";
import { useDecideExpedientMutation } from "./hooks";

export interface ReviewDecisionPanelProps {
  expedient: Expedient;
  currentEtag: string | null;
  role: HumanRole;
  validationSnapshot: ValidationSnapshot | null;
  onDecisionConfirmed?: (result: ReviewResult) => void;
  onRefresh: () => void;
}

interface DecisionFormValues {
  decision: ReviewDecision;
  reason: string;
  duplicateNote: string;
}

export function ReviewDecisionPanel({
  expedient,
  currentEtag,
  role,
  validationSnapshot,
  onDecisionConfirmed,
  onRefresh,
}: ReviewDecisionPanelProps) {
  const decideMutation = useDecideExpedientMutation(expedient.id);
  const [submitError, setSubmitError] = React.useState<string | null>(null);
  const [confirmedResult, setConfirmedResult] = React.useState<ReviewResult | null>(null);
  const [pendingKey, setPendingKey] = React.useState<{ fingerprint: string; key: string } | null>(
    null,
  );

  const isAuthorizedRole = role === "EVALUADOR" || role === "ADMINISTRADOR";
  const isInEvaluation = expedient.state === "EN_EVALUACION";
  const canDecide = isAuthorizedRole && isInEvaluation && Boolean(expedient.revisionId);

  const blockingCount = validationSnapshot
    ? validationSnapshot.findings.filter(isBlockingFinding).length
    : 0;
  const duplicateAlertPresent = hasDuplicateAlert(validationSnapshot);
  const canApproveLocally =
    validationSnapshot !== null && validationSnapshot.status === "READY" && blockingCount === 0;

  const form = useForm<DecisionFormValues>({
    defaultValues: {
      decision: canApproveLocally ? "APPROVE" : "OBSERVE",
      reason: "",
      duplicateNote: "",
    },
  });

  const selectedDecision = useWatch({ control: form.control, name: "decision" });

  const onSubmit = async (values: DecisionFormValues) => {
    setSubmitError(null);
    form.clearErrors();

    if (!expedient.revisionId) {
      setSubmitError("El expediente no cuenta con una revisión vigente para decidir.");
      return;
    }

    const trimmedReason = values.reason.trim();
    const trimmedDuplicateNote = values.duplicateNote.trim();

    const candidatePayload: ReviewRequest = {
      revisionId: validationSnapshot?.revisionId ?? expedient.revisionId,
      inputSeq: validationSnapshot?.inputSeq ?? 0,
      decision: values.decision,
      ...(trimmedReason !== "" ? { reason: trimmedReason } : {}),
      ...(duplicateAlertPresent && trimmedDuplicateNote !== ""
        ? {
            duplicateReview: {
              ruleId: "RN-R06" as const,
              note: trimmedDuplicateNote,
            },
          }
        : {}),
    };

    const parsed = reviewRequestSchema.safeParse(candidatePayload);
    if (!parsed.success) {
      for (const issue of parsed.error.issues) {
        const fieldName = issue.path[0];
        if (fieldName === "reason") {
          form.setError("reason", { message: issue.message });
        } else {
          setSubmitError(issue.message);
        }
      }
      return;
    }

    if (values.decision === "APPROVE" && duplicateAlertPresent && trimmedDuplicateNote === "") {
      form.setError("duplicateNote", {
        message: "RN-R06: Registra la nota de revisión humana de la alerta de duplicidad.",
      });
      return;
    }

    const ifMatch = currentEtag ?? buildStrongEtag(expedient.version);
    const fingerprint = JSON.stringify({ payload: parsed.data, ifMatch });
    const idempotencyKey =
      pendingKey?.fingerprint === fingerprint ? pendingKey.key : generateClientIdempotencyKey();
    setPendingKey({ fingerprint, key: idempotencyKey });

    try {
      const response = await decideMutation.mutateAsync({
        payload: parsed.data,
        ifMatch,
        idempotencyKey,
      });
      setPendingKey(null);
      setConfirmedResult(response.data);
      onDecisionConfirmed?.(response.data);
      onRefresh();
    } catch (err) {
      const mapped = mapReviewApiError(err, "decision");
      if (!mapped.canSafeRetry) {
        setPendingKey(null);
      }
      setSubmitError(
        mapped.correlationId
          ? `${mapped.title}: ${mapped.message} (Ref: ${mapped.correlationId})`
          : `${mapped.title}: ${mapped.message}`,
      );
      if (mapped.requiresReload) {
        onRefresh();
      }
    }
  };

  if (!isAuthorizedRole) {
    return null;
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="flex items-center gap-2 text-base">
            <ClipboardCheck className="size-4 text-brand-700" aria-hidden="true" />
            Decisión de evaluación humana (RN-011 / RN-012 / RN-013)
          </CardTitle>
          <Badge variant={canDecide ? "default" : "secondary"}>
            {canDecide
              ? "Disponible para decidir"
              : `Estado: ${PUBLIC_STATE_LABELS[expedient.state]}`}
          </Badge>
        </div>
        <CardDescription>
          Solo un evaluador o administrador asignado puede emitir la decisión. Ningún cambio de
          estado se aplica localmente sin confirmación del servidor.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {confirmedResult ? (
          <Alert variant="success" role="status">
            <ShieldCheck className="size-4" aria-hidden="true" />
            <AlertTitle>
              Decisión confirmada: {PUBLIC_STATE_LABELS[confirmedResult.state]}
            </AlertTitle>
            <AlertDescription className="text-xs space-y-1">
              <p>
                Revisión <code className="font-mono">{confirmedResult.revisionId.slice(0, 8)}</code>{" "}
                · Nueva versión <code className="font-mono">v{confirmedResult.version}</code>.
              </p>
              {confirmedResult.rpaJobId ? (
                <p>
                  Aprobación registrada y tarea RPA creada atómicamente (D02):{" "}
                  <code className="font-mono">{confirmedResult.rpaJobId}</code>.
                </p>
              ) : null}
            </AlertDescription>
          </Alert>
        ) : null}

        {!canDecide ? (
          <Alert variant="info">
            <AlertTitle>Decisión no editable en el estado actual</AlertTitle>
            <AlertDescription className="text-xs">
              Las decisiones humanas solo pueden emitirse cuando el expediente se encuentra en
              estado <strong>En evaluación</strong> con una revisión vigente.
            </AlertDescription>
          </Alert>
        ) : (
          <Form {...form}>
            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <FormField
                control={form.control}
                name="decision"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Decisión a emitir</FormLabel>
                    <Select value={field.value} onValueChange={field.onChange}>
                      <FormControl>
                        <SelectTrigger aria-label="Tipo de decisión">
                          <SelectValue placeholder="Selecciona una decisión" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="APPROVE" disabled={!canApproveLocally}>
                          Aprobar expediente (crea tarea RPA atómica)
                          {!canApproveLocally ? " — bloqueado por RN-011" : ""}
                        </SelectItem>
                        <SelectItem value="OBSERVE">
                          Observar expediente (permite subsanación del solicitante)
                        </SelectItem>
                        <SelectItem value="REJECT">
                          Rechazar expediente (decisión terminal)
                        </SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              {selectedDecision === "APPROVE" && !canApproveLocally ? (
                <Alert variant="warning">
                  <AlertTriangle className="size-4" aria-hidden="true" />
                  <AlertTitle>Aprobación bloqueada por reglas obligatorias (RN-011)</AlertTitle>
                  <AlertDescription className="text-xs">
                    Corrige los campos bloqueantes o selecciona <strong>Observar</strong> /{" "}
                    <strong>Rechazar</strong>.
                  </AlertDescription>
                </Alert>
              ) : null}

              <FormField
                control={form.control}
                name="reason"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Razón humana{" "}
                      {selectedDecision === "APPROVE"
                        ? "(opcional al aprobar)"
                        : "(obligatoria por RN-013)"}
                    </FormLabel>
                    <FormControl>
                      <Input
                        placeholder={
                          selectedDecision === "OBSERVE"
                            ? "Ej. Adjuntar constancia de pago legible (DOC-R03)..."
                            : selectedDecision === "REJECT"
                              ? "Ej. Cotización vencida y fuera de presupuesto..."
                              : "Ej. Documentación conforme a las reglas del trámite."
                        }
                        {...field}
                      />
                    </FormControl>
                    <FormDescription>
                      RN-013 exige un motivo visible y no vacío para decisiones de observación o
                      rechazo.
                    </FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />

              {duplicateAlertPresent ? (
                <FormField
                  control={form.control}
                  name="duplicateNote"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Nota de revisión de alerta de duplicidad (RN-R06)</FormLabel>
                      <FormControl>
                        <Input
                          placeholder="Ej. Verificado comprobante original; corresponde a periodo distinto..."
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        Documenta la verificación humana de la alerta RN-R06 antes de aprobar.
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              ) : null}

              {submitError ? (
                <Alert variant="destructive" role="alert">
                  <AlertCircle className="size-4" aria-hidden="true" />
                  <AlertTitle>El servidor rechazó la decisión</AlertTitle>
                  <AlertDescription className="text-xs">{submitError}</AlertDescription>
                </Alert>
              ) : null}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                <span className="font-mono text-[11px] text-ink-muted">
                  If-Match: {currentEtag ?? buildStrongEtag(expedient.version)} · inputSeq=
                  {validationSnapshot?.inputSeq ?? 0}
                </span>
                <Button
                  type="submit"
                  variant={selectedDecision === "REJECT" ? "destructive" : "default"}
                  disabled={
                    decideMutation.isPending ||
                    (selectedDecision === "APPROVE" && !canApproveLocally)
                  }
                >
                  {decideMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  ) : (
                    <CheckCircle2 className="size-4" aria-hidden="true" />
                  )}
                  {selectedDecision === "APPROVE"
                    ? "Confirmar aprobación"
                    : selectedDecision === "OBSERVE"
                      ? "Registrar observación"
                      : "Confirmar rechazo"}
                </Button>
              </div>
            </form>
          </Form>
        )}
      </CardContent>
    </Card>
  );
}

/**
 * Standalone Zod RN-013 validation helper form exported for design-system contract tests.
 */
export function DecisionContractValidator({
  onValidSubmit,
}: {
  onValidSubmit?: (req: ReviewRequest) => void;
}) {
  const [validatedPreview, setValidatedPreview] = React.useState<string | null>(null);
  const form = useForm<ReviewRequest>({
    resolver: zodResolver(reviewRequestSchema),
    defaultValues: {
      revisionId: "00000000-0000-4000-8000-000000000202",
      inputSeq: 1,
      decision: "OBSERVE",
      reason: "",
    },
  });

  return (
    <Form {...form}>
      <form
        onSubmit={form.handleSubmit((values) => {
          setValidatedPreview(`Validación Zod OK (${values.decision}).`);
          onValidSubmit?.(values);
        })}
        className="space-y-3"
        noValidate
      >
        <FormField
          control={form.control}
          name="reason"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Razón humana</FormLabel>
              <FormControl>
                <Input {...field} value={field.value ?? ""} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <Button type="submit">Validar esquema Zod</Button>
        {validatedPreview ? <p role="status">{validatedPreview}</p> : null}
      </form>
    </Form>
  );
}
