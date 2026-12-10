import * as React from "react";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Edit3,
  Eye,
  FileSearch,
  FileWarning,
  Loader2,
  X,
} from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { DOCUMENT_SLOT_METADATA } from "@/features/intake/constants";
import { generateClientIdempotencyKey } from "@/features/intake/idempotency";
import { buildStrongEtag } from "@/lib/formatters";
import { correctionRequestSchema } from "@/schemas/contracts";
import type {
  Correction,
  Docc01LineItem,
  Docc02LineItem,
  DocumentListItem,
  DocumentType,
  Expedient,
  ExtractionView,
  FieldEvidenceAnchor,
  HumanRole,
} from "@/types/contracts";
import { EXTRACTION_SCALAR_FIELDS } from "./constants";
import { mapReviewApiError } from "./errors";
import { useCorrectExtractionMutation } from "./hooks";

export interface ExtractionReviewPanelProps {
  expedient: Expedient;
  currentEtag: string | null;
  role: HumanRole;
  requiredDocuments: readonly DocumentType[];
  documents: readonly DocumentListItem[];
  extractions: readonly ExtractionView[];
  isLoading: boolean;
  error: unknown;
  onRefresh: () => void;
  onInspectDocumentPage: (document: DocumentListItem, page?: number) => void;
}

interface EditingFieldState {
  extractionId: string;
  revisionId: string;
  pointer: string;
  label: string;
  draftValue: string;
  setToNull: boolean;
  reason: string;
}

function getFieldValue(record: Record<string, unknown>, key: string): string | null {
  const val = record[key];
  if (val === null || val === undefined) {
    return null;
  }
  return String(val);
}

export function ExtractionReviewPanel({
  expedient,
  currentEtag,
  role,
  requiredDocuments,
  documents,
  extractions,
  isLoading,
  error,
  onRefresh,
  onInspectDocumentPage,
}: ExtractionReviewPanelProps) {
  const correctMutation = useCorrectExtractionMutation(expedient.id);
  const [editing, setEditing] = React.useState<EditingFieldState | null>(null);
  const [formError, setFormError] = React.useState<string | null>(null);
  const [successBanner, setSuccessBanner] = React.useState<string | null>(null);
  const pendingKeyRef = React.useRef<string | null>(null);

  const canCorrect =
    (role === "EVALUADOR" || role === "ADMINISTRADOR") && expedient.state === "EN_EVALUACION";

  const docById = React.useMemo(() => {
    const map = new Map<string, DocumentListItem>();
    for (const d of documents) {
      map.set(d.id, d);
    }
    return map;
  }, [documents]);

  const docByType = React.useMemo(() => {
    const map = new Map<DocumentType, DocumentListItem>();
    for (const d of documents) {
      if (d.active) {
        map.set(d.docType, d);
      }
    }
    return map;
  }, [documents]);

  const extractionByType = React.useMemo(() => {
    const map = new Map<DocumentType, ExtractionView>();
    for (const ext of extractions) {
      map.set(ext.documentType, ext);
    }
    return map;
  }, [extractions]);

  const missingSlots = React.useMemo(
    () => requiredDocuments.filter((slot) => !docByType.has(slot) && !extractionByType.has(slot)),
    [docByType, extractionByType, requiredDocuments],
  );

  const startEdit = (
    extraction: ExtractionView,
    pointer: string,
    label: string,
    currentValue: string | null,
  ) => {
    pendingKeyRef.current = null;
    setFormError(null);
    setSuccessBanner(null);
    setEditing({
      extractionId: extraction.id,
      revisionId: extraction.revisionId,
      pointer,
      label,
      draftValue: currentValue ?? "",
      setToNull: currentValue === null,
      reason: "",
    });
  };

  const handleSaveCorrection = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editing) {
      return;
    }

    setFormError(null);
    setSuccessBanner(null);

    const trimmedValue = editing.draftValue.trim();
    const nextValue = editing.setToNull || trimmedValue === "" ? null : trimmedValue;
    const change: Correction = {
      field: editing.pointer,
      value: nextValue,
    };

    const parsed = correctionRequestSchema.safeParse({
      revisionId: editing.revisionId,
      changes: [change],
      reason: editing.reason.trim(),
    });

    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? "Revisa el valor y el motivo de corrección.");
      return;
    }

    const ifMatch = currentEtag ?? buildStrongEtag(expedient.version);
    const idempotencyKey = pendingKeyRef.current ?? generateClientIdempotencyKey();
    pendingKeyRef.current = idempotencyKey;

    try {
      const result = await correctMutation.mutateAsync({
        extractionId: editing.extractionId,
        payload: parsed.data,
        ifMatch,
        idempotencyKey,
      });
      pendingKeyRef.current = null;
      setEditing(null);
      setSuccessBanner(
        `Corrección guardada (${editing.label} · secuencia inputSeq=${result.data.inputSeq} · versión v${result.data.version}). Validaciones actualizadas automáticamente.`,
      );
      onRefresh();
    } catch (err) {
      const mapped = mapReviewApiError(err, "correction");
      if (!mapped.canSafeRetry) {
        pendingKeyRef.current = null;
      }
      setFormError(
        mapped.correlationId
          ? `${mapped.title}: ${mapped.message} (Ref: ${mapped.correlationId})`
          : `${mapped.title}: ${mapped.message}`,
      );
      if (mapped.requiresReload) {
        onRefresh();
      }
    }
  };

  if (isLoading) {
    return <LoadingState label="Recuperando clasificación y campos extraídos..." />;
  }

  if (error) {
    const mapped = mapReviewApiError(error, "extractions");
    return (
      <ErrorState title={mapped.title} message={mapped.message} error={error} onRetry={onRefresh} />
    );
  }

  return (
    <div className="space-y-4">
      {/* Classification & Missing Document Slots Summary */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <FileSearch className="size-4 text-brand-700" aria-hidden="true" />
            Clasificación documental y cobertura de requisitos
          </CardTitle>
          <CardDescription>
            Comparación de documentos requeridos para {expedient.procedureCode} frente a los
            archivos adjuntos y extracciones publicadas por revisión.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {requiredDocuments.map((slot) => {
              const ext = extractionByType.get(slot);
              const doc = (ext ? docById.get(ext.documentId) : undefined) ?? docByType.get(slot);
              const meta = DOCUMENT_SLOT_METADATA[slot];
              const isMissing = !doc && !ext;

              return (
                <div
                  key={slot}
                  className={`rounded-md border p-3 space-y-1.5 ${
                    isMissing
                      ? "border-amber-300 bg-amber-50/70"
                      : "border-hairline bg-surface-subtle"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant="outline" className="font-mono text-[11px]">
                      {slot}
                    </Badge>
                    {isMissing ? (
                      <Badge variant="warning" className="gap-1 text-[11px]">
                        <FileWarning className="size-3" aria-hidden="true" />
                        Faltante
                      </Badge>
                    ) : ext ? (
                      <Badge variant="success" className="text-[11px]">
                        Extraído (seq {ext.inputSeq})
                      </Badge>
                    ) : (
                      <Badge variant="secondary" className="text-[11px]">
                        Adjunto sin extraer
                      </Badge>
                    )}
                  </div>
                  <p className="text-xs font-semibold text-ink">{meta.label}</p>
                  {doc ? (
                    <div className="flex items-center justify-between gap-2 pt-1">
                      <span
                        className="truncate text-[11px] text-ink-muted"
                        title={doc.originalName}
                      >
                        {doc.originalName} (v{doc.version})
                      </span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="h-7 px-2 text-xs"
                        onClick={() => onInspectDocumentPage(doc, 1)}
                      >
                        <Eye className="size-3" aria-hidden="true" />
                        Ver
                      </Button>
                    </div>
                  ) : (
                    <p className="text-[11px] text-amber-900">
                      Documento ausente en la revisión (RN-005 / RN-011).
                    </p>
                  )}
                </div>
              );
            })}
          </div>

          {missingSlots.length > 0 ? (
            <Alert variant="warning">
              <AlertTriangle className="size-4" aria-hidden="true" />
              <AlertTitle>Documentos obligatorios faltantes: {missingSlots.join(", ")}</AlertTitle>
              <AlertDescription className="text-xs">
                Los documentos ausentes generan hallazgos bloqueantes en validación y requieren
                observación y subsanación del solicitante antes de aprobar.
              </AlertDescription>
            </Alert>
          ) : null}
        </CardContent>
      </Card>

      {successBanner ? (
        <Alert variant="success" role="status">
          <CheckCircle2 className="size-4" aria-hidden="true" />
          <AlertTitle>Corrección registrada (RN-010)</AlertTitle>
          <AlertDescription className="text-xs">{successBanner}</AlertDescription>
        </Alert>
      ) : null}

      {extractions.length === 0 ? (
        <EmptyState
          title="Sin extracciones publicadas todavía"
          description="Cuando el procesamiento IA finalice satisfactoriamente, los campos extraídos, evidencias documentales y controles de corrección aparecerán aquí."
        />
      ) : (
        extractions.map((extraction) => {
          const doc =
            docById.get(extraction.documentId) ?? docByType.get(extraction.documentType) ?? null;
          const scalarDescriptors = EXTRACTION_SCALAR_FIELDS[extraction.documentType];
          const originalMap = extraction.original as unknown as Record<string, unknown>;
          const effectiveMap = extraction.effective as unknown as Record<string, unknown>;
          const lineItems =
            extraction.documentType === "DOC-C01"
              ? extraction.effective.items
              : extraction.documentType === "DOC-C02"
                ? extraction.effective.items
                : null;

          return (
            <Card key={extraction.id}>
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="outline" className="font-mono">
                        {extraction.documentType}
                      </Badge>
                      <CardTitle className="text-base">
                        {DOCUMENT_SLOT_METADATA[extraction.documentType].label}
                      </CardTitle>
                      <Badge variant="secondary" className="font-mono text-[11px]">
                        inputSeq={extraction.inputSeq}
                      </Badge>
                    </div>
                    <CardDescription>
                      {doc
                        ? `Archivo fuente: ${doc.originalName} (v${doc.version})`
                        : `Documento ID: ${extraction.documentId.slice(0, 8)}`}
                      {canCorrect
                        ? " · Puedes corregir campos sustentados en el original con motivo obligatorio."
                        : ""}
                    </CardDescription>
                  </div>

                  {doc ? (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => onInspectDocumentPage(doc, 1)}
                    >
                      <Eye className="size-3.5" aria-hidden="true" />
                      Abrir original
                    </Button>
                  ) : null}
                </div>
              </CardHeader>

              <CardContent className="space-y-4">
                <div className="overflow-x-auto rounded-md border border-hairline">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead className="bg-surface-subtle text-ink-muted">
                      <tr className="border-b border-hairline">
                        <th className="px-3 py-2 font-semibold">Campo</th>
                        <th className="px-3 py-2 font-semibold">Valor vigente</th>
                        <th className="px-3 py-2 font-semibold">Evidencia documental</th>
                        {canCorrect ? (
                          <th className="px-3 py-2 text-right font-semibold">Corrección</th>
                        ) : null}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-hairline-subtle">
                      {scalarDescriptors.map((descriptor) => {
                        const originalVal = getFieldValue(originalMap, descriptor.key);
                        const effectiveVal = getFieldValue(effectiveMap, descriptor.key);
                        const isCorrected = originalVal !== effectiveVal;
                        const anchors: FieldEvidenceAnchor[] =
                          extraction.fieldEvidence[descriptor.pointer] ?? [];
                        const isEditingThis =
                          editing?.extractionId === extraction.id &&
                          editing.pointer === descriptor.pointer;

                        return (
                          <React.Fragment key={descriptor.pointer}>
                            <tr className={effectiveVal === null ? "bg-amber-50/40" : ""}>
                              <td className="px-3 py-2.5 align-top">
                                <span className="font-medium text-ink">{descriptor.label}</span>
                                <span className="block font-mono text-[10px] text-ink-muted">
                                  {descriptor.pointer}
                                </span>
                              </td>
                              <td className="px-3 py-2.5 align-top space-y-1">
                                {effectiveVal !== null ? (
                                  <span className="font-mono text-xs text-ink break-words">
                                    {effectiveVal}
                                  </span>
                                ) : (
                                  <Badge variant="warning" className="text-[10px]">
                                    No identificado / ilegible
                                  </Badge>
                                )}
                                {isCorrected ? (
                                  <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-brand-700">
                                    <Badge variant="default" className="text-[10px]">
                                      Corregido
                                    </Badge>
                                    <span className="text-ink-muted">
                                      Original IA:{" "}
                                      <code className="font-mono">{originalVal ?? "null"}</code>
                                    </span>
                                  </div>
                                ) : null}
                              </td>
                              <td className="px-3 py-2.5 align-top">
                                {anchors.length > 0 ? (
                                  <div className="space-y-1">
                                    {anchors.map((anchor, aIdx) => (
                                      <div
                                        key={`${descriptor.pointer}-${anchor.page}-${aIdx}`}
                                        className="flex flex-wrap items-center gap-1.5"
                                      >
                                        {doc ? (
                                          <Button
                                            type="button"
                                            variant="outline"
                                            size="sm"
                                            className="h-6 px-2 font-mono text-[11px]"
                                            onClick={() => onInspectDocumentPage(doc, anchor.page)}
                                          >
                                            Pág. {anchor.page}
                                          </Button>
                                        ) : (
                                          <Badge
                                            variant="secondary"
                                            className="font-mono text-[10px]"
                                          >
                                            Pág. {anchor.page}
                                          </Badge>
                                        )}
                                        {anchor.excerpt ? (
                                          <span className="text-[11px] text-ink-secondary italic">
                                            “{anchor.excerpt}”
                                          </span>
                                        ) : null}
                                      </div>
                                    ))}
                                  </div>
                                ) : (
                                  <span className="text-[11px] text-ink-muted">
                                    Sin ancla citada
                                  </span>
                                )}
                              </td>
                              {canCorrect ? (
                                <td className="px-3 py-2.5 align-top text-right">
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    className="h-7 px-2 text-xs"
                                    aria-label={`Corregir ${descriptor.label} en ${extraction.documentType}`}
                                    onClick={() =>
                                      startEdit(
                                        extraction,
                                        descriptor.pointer,
                                        `${extraction.documentType} · ${descriptor.label}`,
                                        effectiveVal,
                                      )
                                    }
                                  >
                                    <Edit3 className="size-3.5" aria-hidden="true" />
                                    Corregir
                                  </Button>
                                </td>
                              ) : null}
                            </tr>

                            {isEditingThis && editing ? (
                              <tr className="bg-brand-50/40">
                                <td colSpan={canCorrect ? 4 : 3} className="p-3">
                                  <form
                                    onSubmit={(e) => void handleSaveCorrection(e)}
                                    className="space-y-3"
                                  >
                                    <div className="flex items-center justify-between gap-2">
                                      <p className="text-xs font-semibold text-ink">
                                        Corregir {descriptor.label} ({descriptor.pointer})
                                      </p>
                                      <Button
                                        type="button"
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => setEditing(null)}
                                      >
                                        <X className="size-3.5" aria-hidden="true" />
                                        Cancelar
                                      </Button>
                                    </div>

                                    <div className="grid gap-3 sm:grid-cols-2">
                                      <div className="space-y-1">
                                        <Label htmlFor={`correction-value-${descriptor.key}`}>
                                          Nuevo valor{" "}
                                          {descriptor.inputHint ? `(${descriptor.inputHint})` : ""}
                                        </Label>
                                        <Input
                                          id={`correction-value-${descriptor.key}`}
                                          value={editing.draftValue}
                                          disabled={editing.setToNull}
                                          placeholder={
                                            descriptor.inputHint ?? "Ingresa el valor verificado"
                                          }
                                          onChange={(e) =>
                                            setEditing((prev) =>
                                              prev ? { ...prev, draftValue: e.target.value } : prev,
                                            )
                                          }
                                        />
                                        <label className="flex items-center gap-1.5 text-[11px] text-ink-secondary cursor-pointer">
                                          <input
                                            type="checkbox"
                                            checked={editing.setToNull}
                                            onChange={(e) =>
                                              setEditing((prev) =>
                                                prev
                                                  ? {
                                                      ...prev,
                                                      setToNull: e.target.checked,
                                                      draftValue: e.target.checked
                                                        ? ""
                                                        : prev.draftValue,
                                                    }
                                                  : prev,
                                              )
                                            }
                                          />
                                          Marcar como no identificable (null)
                                        </label>
                                      </div>

                                      <div className="space-y-1">
                                        <Label htmlFor={`correction-reason-${descriptor.key}`}>
                                          Motivo de corrección (RN-010, obligatorio)
                                        </Label>
                                        <Input
                                          id={`correction-reason-${descriptor.key}`}
                                          value={editing.reason}
                                          placeholder="Ej. Verificado en original pág. 1..."
                                          onChange={(e) =>
                                            setEditing((prev) =>
                                              prev ? { ...prev, reason: e.target.value } : prev,
                                            )
                                          }
                                        />
                                      </div>
                                    </div>

                                    {formError ? (
                                      <Alert variant="destructive" role="alert">
                                        <AlertCircle className="size-4" aria-hidden="true" />
                                        <AlertDescription className="text-xs">
                                          {formError}
                                        </AlertDescription>
                                      </Alert>
                                    ) : null}

                                    <div className="flex justify-end gap-2">
                                      <Button
                                        type="button"
                                        variant="outline"
                                        size="sm"
                                        onClick={() => setEditing(null)}
                                      >
                                        Cancelar
                                      </Button>
                                      <Button
                                        type="submit"
                                        size="sm"
                                        disabled={correctMutation.isPending}
                                      >
                                        {correctMutation.isPending ? (
                                          <Loader2
                                            className="size-3.5 animate-spin"
                                            aria-hidden="true"
                                          />
                                        ) : null}
                                        Guardar corrección y revalidar
                                      </Button>
                                    </div>
                                  </form>
                                </td>
                              </tr>
                            ) : null}
                          </React.Fragment>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {/* Line Items Table for DOC-C01 and DOC-C02 */}
                {Array.isArray(lineItems) && lineItems.length > 0 ? (
                  <div className="space-y-2">
                    <p className="text-xs font-semibold text-ink">
                      Partidas / ítems extraídos ({lineItems.length})
                    </p>
                    <div className="overflow-x-auto rounded-md border border-hairline">
                      {extraction.documentType === "DOC-C01" ? (
                        <table className="w-full border-collapse text-left text-xs">
                          <thead className="bg-surface-subtle text-ink-muted">
                            <tr className="border-b border-hairline">
                              <th className="px-2.5 py-1.5">#</th>
                              <th className="px-2.5 py-1.5">SKU</th>
                              <th className="px-2.5 py-1.5">Descripción</th>
                              <th className="px-2.5 py-1.5">Unidad</th>
                              <th className="px-2.5 py-1.5 text-right">Cantidad</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-hairline-subtle">
                            {(lineItems as Docc01LineItem[]).map((item, idx) => (
                              <tr key={idx}>
                                <td className="px-2.5 py-1.5 font-mono text-ink-muted">
                                  {idx + 1}
                                </td>
                                <td className="px-2.5 py-1.5 font-mono">{item.sku ?? "—"}</td>
                                <td className="px-2.5 py-1.5">{item.name ?? "—"}</td>
                                <td className="px-2.5 py-1.5">{item.unit ?? "—"}</td>
                                <td className="px-2.5 py-1.5 text-right font-mono">
                                  {item.quantity ?? "—"}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      ) : (
                        <table className="w-full border-collapse text-left text-xs">
                          <thead className="bg-surface-subtle text-ink-muted">
                            <tr className="border-b border-hairline">
                              <th className="px-2.5 py-1.5">#</th>
                              <th className="px-2.5 py-1.5">SKU</th>
                              <th className="px-2.5 py-1.5">Descripción</th>
                              <th className="px-2.5 py-1.5">Unidad</th>
                              <th className="px-2.5 py-1.5 text-right">Cant.</th>
                              <th className="px-2.5 py-1.5 text-right">P. Unit.</th>
                              <th className="px-2.5 py-1.5 text-right">Total línea</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-hairline-subtle">
                            {(lineItems as Docc02LineItem[]).map((item, idx) => (
                              <tr key={idx}>
                                <td className="px-2.5 py-1.5 font-mono text-ink-muted">
                                  {idx + 1}
                                </td>
                                <td className="px-2.5 py-1.5 font-mono">{item.sku ?? "—"}</td>
                                <td className="px-2.5 py-1.5">{item.name ?? "—"}</td>
                                <td className="px-2.5 py-1.5">{item.unit ?? "—"}</td>
                                <td className="px-2.5 py-1.5 text-right font-mono">
                                  {item.quantity ?? "—"}
                                </td>
                                <td className="px-2.5 py-1.5 text-right font-mono">
                                  {item.unitPrice ?? "—"}
                                </td>
                                <td className="px-2.5 py-1.5 text-right font-mono">
                                  {item.lineTotal ?? item.lineSubtotal ?? "—"}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                    </div>
                  </div>
                ) : null}
              </CardContent>
            </Card>
          );
        })
      )}
    </div>
  );
}
