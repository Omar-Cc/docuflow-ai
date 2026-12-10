import { CheckCircle2, CircleDashed, Eye, History, Info, RefreshCw, Upload } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatFileSize, formatLimaDateTime } from "@/lib/formatters";
import type { DocumentListItem, DocumentType } from "@/types/contracts";
import { DOCUMENT_SLOT_METADATA } from "./constants";

export interface DocumentChecklistProps {
  requiredDocuments: readonly DocumentType[];
  activeDocuments: readonly DocumentListItem[];
  canUpload: boolean;
  selectedDocumentId?: string | null;
  activeUploadSlot?: DocumentType | null;
  onSelectSlotForUpload: (docType: DocumentType) => void;
  onInspectDocument: (doc: DocumentListItem) => void;
  onInspectSlotVersions: (docType: DocumentType) => void;
}

export function DocumentChecklist({
  requiredDocuments,
  activeDocuments,
  canUpload,
  selectedDocumentId,
  activeUploadSlot,
  onSelectSlotForUpload,
  onInspectDocument,
  onInspectSlotVersions,
}: DocumentChecklistProps) {
  const activeBySlot = new Map<DocumentType, DocumentListItem>();
  for (const doc of activeDocuments) {
    if (doc.active && !activeBySlot.has(doc.docType)) {
      activeBySlot.set(doc.docType, doc);
    }
  }

  const totalRequired = requiredDocuments.length;
  const attachedCount = requiredDocuments.filter((slot) => activeBySlot.has(slot)).length;
  const progressPercent = totalRequired > 0 ? Math.round((attachedCount / totalRequired) * 100) : 0;

  return (
    <Card>
      <CardHeader className="space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <CardTitle className="text-base">Checklist documental del trámite</CardTitle>
            <CardDescription>
              Requisitos obtenidos del catálogo oficial y estado real de adjuntos registrados en el
              servidor.
            </CardDescription>
          </div>
          <Badge
            variant={attachedCount === totalRequired && totalRequired > 0 ? "success" : "secondary"}
          >
            {attachedCount} de {totalRequired} adjuntos ({progressPercent}%)
          </Badge>
        </div>

        <div className="space-y-1.5">
          <div
            role="progressbar"
            aria-label="Progreso documental del borrador"
            aria-valuemin={0}
            aria-valuemax={totalRequired}
            aria-valuenow={attachedCount}
            className="h-2 w-full overflow-hidden rounded-full bg-surface-subtle border border-hairline-subtle"
          >
            <div
              className="h-full bg-brand-700 transition-all"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
          <p className="text-xs text-ink-muted">
            {attachedCount === totalRequired && totalRequired > 0
              ? "Todos los requisitos obligatorios tienen un documento adjunto guardado en el borrador."
              : "Puedes guardar tu avance como borrador aunque queden requisitos pendientes por adjuntar."}
          </p>
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        <Alert variant="info">
          <Info className="size-4" aria-hidden="true" />
          <AlertTitle>Documento adjunto no equivale a documento validado</AlertTitle>
          <AlertDescription className="text-xs">
            Los archivos marcados como <strong>Adjunto</strong> han sido recibidos y custodiados por
            el servidor en tu borrador. La extracción de datos y validación documental automática se
            realizarán en una etapa posterior.
          </AlertDescription>
        </Alert>

        <ul className="space-y-3" aria-label="Lista de requisitos documentales">
          {requiredDocuments.map((docType) => {
            const slotMeta = DOCUMENT_SLOT_METADATA[docType];
            const activeDoc = activeBySlot.get(docType) ?? null;
            const isInspecting = activeDoc !== null && selectedDocumentId === activeDoc.id;
            const isTargetUpload = activeUploadSlot === docType;

            return (
              <li
                key={docType}
                data-doc-slot={docType}
                className={`rounded-lg border p-4 transition-colors ${
                  isTargetUpload ? "border-brand-700 bg-brand-50/30" : "border-hairline bg-surface"
                }`}
              >
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      {activeDoc ? (
                        <CheckCircle2
                          className="size-4 shrink-0 text-emerald-700"
                          aria-hidden="true"
                        />
                      ) : (
                        <CircleDashed
                          className="size-4 shrink-0 text-amber-600"
                          aria-hidden="true"
                        />
                      )}
                      <Badge variant="outline" className="font-mono">
                        {docType}
                      </Badge>
                      <span className="font-medium text-sm text-ink">{slotMeta.label}</span>
                      {activeDoc ? (
                        <Badge variant="success">Adjunto · v{activeDoc.version}</Badge>
                      ) : (
                        <Badge variant="warning">Pendiente</Badge>
                      )}
                    </div>

                    <p className="text-xs text-ink-muted">{slotMeta.description}</p>

                    {activeDoc ? (
                      <div className="rounded-md border border-hairline-subtle bg-surface-subtle px-3 py-2 text-xs space-y-0.5">
                        <p className="font-medium text-ink break-words">{activeDoc.originalName}</p>
                        <p className="font-mono text-[11px] text-ink-muted">
                          Versión {activeDoc.version} · {formatFileSize(activeDoc.sizeBytes)}
                          {activeDoc.pages !== null
                            ? ` · ${activeDoc.pages} ${activeDoc.pages === 1 ? "página" : "páginas"}`
                            : " · Imagen"}
                          {" · "}
                          {formatLimaDateTime(activeDoc.uploadedAt)}
                        </p>
                      </div>
                    ) : null}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    {activeDoc ? (
                      <>
                        <Button
                          type="button"
                          variant={isInspecting ? "default" : "outline"}
                          size="sm"
                          onClick={() => onInspectDocument(activeDoc)}
                        >
                          <Eye className="size-3.5" aria-hidden="true" />
                          Ver original
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => onInspectSlotVersions(docType)}
                        >
                          <History className="size-3.5" aria-hidden="true" />
                          Versiones
                        </Button>
                      </>
                    ) : null}

                    {canUpload ? (
                      <Button
                        type="button"
                        variant={activeDoc ? "outline" : "default"}
                        size="sm"
                        onClick={() => onSelectSlotForUpload(docType)}
                      >
                        {activeDoc ? (
                          <>
                            <RefreshCw className="size-3.5" aria-hidden="true" />
                            Sustituir
                          </>
                        ) : (
                          <>
                            <Upload className="size-3.5" aria-hidden="true" />
                            Adjuntar
                          </>
                        )}
                      </Button>
                    ) : null}
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      </CardContent>
    </Card>
  );
}
