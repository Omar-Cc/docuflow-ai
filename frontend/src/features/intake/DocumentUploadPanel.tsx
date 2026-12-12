import * as React from "react";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  FileUp,
  Loader2,
  RefreshCw,
  Upload,
  X,
} from "lucide-react";
import { isApiError } from "@/api/errors";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useAuth } from "@/features/identity/auth-context";
import { formatFileSize } from "@/lib/formatters";
import type { DocumentItem, DocumentType } from "@/types/contracts";
import {
  ALLOWED_DOCUMENT_ACCEPT,
  DOCUMENT_SLOT_METADATA,
  MAX_DOCUMENT_SIZE_BYTES,
  MAX_PDF_PAGES,
} from "./constants";
import { mapIntakeApiError, type IntakeErrorFeedback } from "./errors";
import {
  validateDocumentFilePreliminary,
  type PreliminaryValidationResult,
} from "./file-validation";
import { useUploadDocumentMutation } from "./hooks";
import { buildFileFingerprint, generateClientIdempotencyKey } from "./idempotency";

export interface DocumentUploadPanelHandle {
  selectFileForSlot: (docType: DocumentType) => void;
}

export interface DocumentUploadPanelProps {
  ref?: React.Ref<DocumentUploadPanelHandle>;
  expedientId: string;
  requiredDocuments: readonly DocumentType[];
  currentEtag: string | null;
  currentVersion: number;
  selectedDocType: DocumentType;
  onDocTypeChange: (docType: DocumentType) => void;
  hasExistingDocumentInSlot: boolean;
  onReloadExpedient: () => Promise<void>;
  onUploadConfirmed: (uploaded: DocumentItem, newEtag: string | null) => void;
}

interface UploadIntentState {
  idempotencyKey: string;
  docType: DocumentType;
  fileFingerprint: string;
  ifMatchUsed: string;
}

export function DocumentUploadPanel(props: DocumentUploadPanelProps) {
  const { isAuthenticated, sessionEpoch } = useAuth();
  if (!isAuthenticated) {
    return null;
  }
  return <DocumentUploadPanelContent key={sessionEpoch} {...props} />;
}

function DocumentUploadPanelContent({
  ref,
  expedientId,
  requiredDocuments,
  currentEtag,
  currentVersion,
  selectedDocType,
  onDocTypeChange,
  hasExistingDocumentInSlot,
  onReloadExpedient,
  onUploadConfirmed,
}: DocumentUploadPanelProps) {
  const uploadMutation = useUploadDocumentMutation(expedientId);

  const fileInputRef = React.useRef<HTMLInputElement | null>(null);
  const uploadAbortRef = React.useRef<AbortController | null>(null);
  const intentRef = React.useRef<UploadIntentState | null>(null);
  const validationSeqRef = React.useRef<number>(0);

  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const [validatingFile, setValidatingFile] = React.useState<boolean>(false);
  const [preliminaryResult, setPreliminaryResult] =
    React.useState<PreliminaryValidationResult | null>(null);
  const [uploadError, setUploadError] = React.useState<IntakeErrorFeedback | null>(null);
  const [staleConflictActive, setStaleConflictActive] = React.useState<boolean>(false);
  const [reloadingForStale, setReloadingForStale] = React.useState<boolean>(false);
  const [confirmedUpload, setConfirmedUpload] = React.useState<{
    document: DocumentItem;
    filename: string;
  } | null>(null);

  const clearSelectedFile = React.useCallback(() => {
    validationSeqRef.current += 1;
    setSelectedFile(null);
    setValidatingFile(false);
    setPreliminaryResult(null);
    setUploadError(null);
    setStaleConflictActive(false);
    intentRef.current = null;
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }, []);

  // Cancel any in-flight upload on unmount (including logout/session reset via key={sessionEpoch})
  React.useEffect(() => {
    return () => {
      if (uploadAbortRef.current && !uploadAbortRef.current.signal.aborted) {
        uploadAbortRef.current.abort();
      }
      uploadAbortRef.current = null;
    };
  }, []);

  // Changing target slot starts a new logical upload intention
  const handleSlotChange = (nextSlot: DocumentType) => {
    if (uploadMutation.isPending) {
      return;
    }
    onDocTypeChange(nextSlot);
    if (nextSlot === selectedDocType) {
      return;
    }
    intentRef.current = null;
    setUploadError(null);
    setStaleConflictActive(false);
    setConfirmedUpload(null);
  };

  React.useImperativeHandle(ref, () => ({
    selectFileForSlot(docType) {
      const fileInput = fileInputRef.current;
      if (!fileInput || fileInput.disabled) {
        return;
      }
      if (docType !== selectedDocType) {
        clearSelectedFile();
      }
      handleSlotChange(docType);
      fileInput.focus();
      fileInput.click();
    },
  }));

  const handleFileSelected = async (file: File | null) => {
    setUploadError(null);
    setStaleConflictActive(false);
    setConfirmedUpload(null);
    intentRef.current = null;

    if (!file) {
      clearSelectedFile();
      return;
    }

    const seq = validationSeqRef.current + 1;
    validationSeqRef.current = seq;
    setSelectedFile(file);
    setValidatingFile(true);
    setPreliminaryResult(null);

    const result = await validateDocumentFilePreliminary(file);
    if (validationSeqRef.current !== seq) {
      return;
    }

    setPreliminaryResult(result);
    setValidatingFile(false);
  };

  const executeUpload = async (mode: "normal" | "retry_same_intent" | "fresh_after_reload") => {
    if (!selectedFile || !preliminaryResult?.ok || uploadMutation.isPending) {
      return;
    }

    const fileFingerprint = buildFileFingerprint(selectedFile);
    const effectiveIfMatch = currentEtag;

    if (!effectiveIfMatch) {
      setUploadError({
        title: "Versión de expediente requerida",
        message:
          "No se dispone de la versión vigente del expediente (cabecera If-Match). Recarga el expediente antes de subir el archivo.",
        correlationId: null,
        status: 428,
        canSafeRetry: false,
        requiresReload: true,
        isIdempotencyConflict: false,
      });
      return;
    }

    let idempotencyKey: string;
    let ifMatchToSend: string;

    if (
      mode === "retry_same_intent" &&
      intentRef.current &&
      intentRef.current.docType === selectedDocType &&
      intentRef.current.fileFingerprint === fileFingerprint
    ) {
      // Preserve exact idempotency key and If-Match for safe retry of identical logical intent
      idempotencyKey = intentRef.current.idempotencyKey;
      ifMatchToSend = intentRef.current.ifMatchUsed;
    } else if (
      mode === "normal" &&
      intentRef.current &&
      intentRef.current.docType === selectedDocType &&
      intentRef.current.fileFingerprint === fileFingerprint &&
      intentRef.current.ifMatchUsed === effectiveIfMatch
    ) {
      idempotencyKey = intentRef.current.idempotencyKey;
      ifMatchToSend = intentRef.current.ifMatchUsed;
    } else {
      // New logical intent or user explicitly confirmed uploading against a reloaded newer version
      idempotencyKey = generateClientIdempotencyKey();
      ifMatchToSend = effectiveIfMatch;
      intentRef.current = {
        idempotencyKey,
        docType: selectedDocType,
        fileFingerprint,
        ifMatchUsed: ifMatchToSend,
      };
    }

    setUploadError(null);
    setStaleConflictActive(false);
    setConfirmedUpload(null);

    const controller = new AbortController();
    uploadAbortRef.current = controller;

    try {
      const response = await uploadMutation.mutateAsync({
        docType: selectedDocType,
        file: selectedFile,
        ifMatch: ifMatchToSend,
        idempotencyKey,
        signal: controller.signal,
      });

      if (controller.signal.aborted) {
        return;
      }

      const uploadedFilename = selectedFile.name;
      clearSelectedFile();
      setConfirmedUpload({
        document: response.data,
        filename: uploadedFilename,
      });
      onUploadConfirmed(response.data, response.etag);
    } catch (error: unknown) {
      if (controller.signal.aborted || (isApiError(error) && error.isAborted)) {
        return;
      }

      const mapped = mapIntakeApiError(error, "upload");
      setUploadError(mapped);

      if (isApiError(error) && (error.isPreconditionFailed || error.isPreconditionRequired)) {
        setStaleConflictActive(true);
        setReloadingForStale(true);
        try {
          await onReloadExpedient();
        } finally {
          setReloadingForStale(false);
        }
      }
    } finally {
      if (uploadAbortRef.current === controller) {
        uploadAbortRef.current = null;
      }
    }
  };

  const slotMeta = DOCUMENT_SLOT_METADATA[selectedDocType];
  const canSubmit =
    Boolean(selectedFile) &&
    Boolean(preliminaryResult?.ok) &&
    !validatingFile &&
    !uploadMutation.isPending &&
    !reloadingForStale;

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <CardTitle className="text-base">
              {hasExistingDocumentInSlot
                ? "Sustituir documento con nueva versión"
                : "Adjuntar documento al borrador"}
            </CardTitle>
            <CardDescription>
              Admite PDF, JPG/JPEG y PNG hasta {MAX_DOCUMENT_SIZE_BYTES.toLocaleString("es-PE")}{" "}
              bytes (10 MB) y máximo {MAX_PDF_PAGES} páginas en PDF.{" "}
              {hasExistingDocumentInSlot
                ? "Las versiones anteriores se conservan intactas en el historial."
                : "La validación definitiva la realiza el servidor al recibir el archivo."}
            </CardDescription>
          </div>
          <Badge variant="outline" className="font-mono text-xs">
            Versión del expediente: v{currentVersion}
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="grid gap-4 md:grid-cols-12">
          <div className="md:col-span-5 space-y-1.5">
            <label htmlFor="upload-doc-type" className="block text-xs font-medium text-ink">
              Requisito documental
            </label>
            <Select
              value={selectedDocType}
              onValueChange={(value) => handleSlotChange(value as DocumentType)}
              disabled={uploadMutation.isPending}
            >
              <SelectTrigger id="upload-doc-type" aria-label="Seleccionar requisito documental">
                <SelectValue placeholder="Selecciona un requisito" />
              </SelectTrigger>
              <SelectContent>
                {requiredDocuments.map((docType) => (
                  <SelectItem key={docType} value={docType}>
                    {docType} — {DOCUMENT_SLOT_METADATA[docType].label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <p className="text-xs text-ink-muted">{slotMeta.description}</p>
          </div>

          <div className="md:col-span-7 space-y-1.5">
            <label htmlFor="document-file-input" className="block text-xs font-medium text-ink">
              Archivo a cargar (PDF, JPG/JPEG o PNG)
            </label>
            <div className="flex flex-col gap-2 rounded-md border border-dashed border-hairline-strong bg-surface-subtle p-3.5">
              <input
                ref={fileInputRef}
                id="document-file-input"
                type="file"
                accept={ALLOWED_DOCUMENT_ACCEPT}
                disabled={uploadMutation.isPending}
                onChange={(event) => {
                  const file = event.target.files?.[0] ?? null;
                  void handleFileSelected(file);
                }}
                className="block w-full text-xs text-ink file:mr-3 file:rounded-md file:border file:border-hairline file:bg-surface file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-ink hover:file:bg-brand-50 cursor-pointer disabled:opacity-60"
              />
              <p className="text-[11px] text-ink-muted">
                Tamaño máximo: 10,000,000 bytes (10 MB) · PDF hasta 10 páginas · Sin cifrado ni
                contraseña.
              </p>
            </div>
          </div>
        </div>

        {/* Selected File Summary & Preliminary Check */}
        {selectedFile ? (
          <div className="rounded-md border border-hairline bg-surface-subtle p-3.5 space-y-2">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="flex items-start gap-2.5 min-w-0">
                <FileUp className="mt-0.5 size-4 shrink-0 text-brand-700" aria-hidden="true" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-ink break-words">{selectedFile.name}</p>
                  <p className="font-mono text-xs text-ink-muted">
                    {formatFileSize(selectedFile.size)} ({selectedFile.size.toLocaleString("es-PE")}{" "}
                    bytes)
                    {preliminaryResult?.localPdfPages !== null &&
                    preliminaryResult?.localPdfPages !== undefined
                      ? ` · ${preliminaryResult.localPdfPages} ${
                          preliminaryResult.localPdfPages === 1 ? "página" : "páginas"
                        }`
                      : ""}
                  </p>
                </div>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={uploadMutation.isPending}
                onClick={clearSelectedFile}
              >
                <X className="size-3.5" aria-hidden="true" />
                Quitar
              </Button>
            </div>

            {validatingFile ? (
              <p role="status" className="flex items-center gap-2 text-xs text-ink-secondary">
                <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
                Verificando formato y límites del archivo...
              </p>
            ) : preliminaryResult ? (
              preliminaryResult.ok ? (
                <p className="text-xs text-emerald-800">{preliminaryResult.note}</p>
              ) : (
                <Alert variant="destructive" role="alert">
                  <AlertCircle className="size-4" aria-hidden="true" />
                  <AlertTitle>El archivo no cumple las condiciones preliminares</AlertTitle>
                  <AlertDescription className="text-xs">
                    {preliminaryResult.errorMessage}
                  </AlertDescription>
                </Alert>
              )
            ) : null}
          </div>
        ) : null}

        {/* Uploading In-Progress Indicator (honest indeterminate state, zero fake percentage) */}
        {uploadMutation.isPending ? (
          <div
            role="status"
            className="flex items-center gap-3 rounded-md border border-brand-200 bg-brand-50/60 px-4 py-3 text-sm text-brand-900"
          >
            <Loader2 className="size-4 animate-spin shrink-0" aria-hidden="true" />
            <span>
              Enviando <strong>{selectedFile?.name}</strong> al servidor y ejecutando validación
              documental...
            </span>
          </div>
        ) : null}

        {/* Confirmed Server Upload Result */}
        {confirmedUpload ? (
          <Alert variant="success" role="status">
            <CheckCircle2 className="size-4" aria-hidden="true" />
            <AlertTitle>
              Documento guardado correctamente ({confirmedUpload.document.docType} · v
              {confirmedUpload.document.version})
            </AlertTitle>
            <AlertDescription className="text-xs space-y-1">
              <p>
                Archivo confirmado: <strong>{confirmedUpload.filename}</strong> (
                {formatFileSize(confirmedUpload.document.sizeBytes)}
                {confirmedUpload.document.pages !== null
                  ? `, ${confirmedUpload.document.pages} ${
                      confirmedUpload.document.pages === 1 ? "página" : "páginas"
                    }`
                  : ""}
                ). El expediente se actualizó a la versión{" "}
                <span className="font-mono font-semibold">
                  v{confirmedUpload.document.expedientVersion}
                </span>
                .
              </p>
            </AlertDescription>
          </Alert>
        ) : null}

        {/* Stale Version (412 / 428) Explicit Recovery Banner */}
        {uploadError && staleConflictActive ? (
          <Alert variant="warning" role="alert">
            <AlertTriangle className="size-4" aria-hidden="true" />
            <AlertTitle>{uploadError.title}</AlertTitle>
            <AlertDescription className="space-y-2.5 text-xs">
              <p>{uploadError.message}</p>
              {reloadingForStale ? (
                <p className="flex items-center gap-2 font-medium">
                  <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
                  Recuperando versión vigente del expediente desde el servidor...
                </p>
              ) : (
                <p className="font-medium">
                  Estado actual sincronizado: versión{" "}
                  <span className="font-mono">v{currentVersion}</span>. Revisa los documentos
                  vigentes arriba antes de decidir si deseas continuar con tu carga.
                </p>
              )}
              {uploadError.correlationId ? (
                <p className="font-mono opacity-80">Referencia: {uploadError.correlationId}</p>
              ) : null}
              <div className="flex flex-wrap gap-2 pt-1">
                <Button
                  type="button"
                  size="sm"
                  disabled={!canSubmit}
                  onClick={() => void executeUpload("fresh_after_reload")}
                >
                  <Upload className="size-3.5" aria-hidden="true" />
                  Continuar y cargar sobre v{currentVersion}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={reloadingForStale}
                  onClick={clearSelectedFile}
                >
                  Cancelar carga
                </Button>
              </div>
            </AlertDescription>
          </Alert>
        ) : uploadError ? (
          <Alert variant="destructive" role="alert">
            <AlertCircle className="size-4" aria-hidden="true" />
            <AlertTitle>{uploadError.title}</AlertTitle>
            <AlertDescription className="space-y-2 text-xs">
              <p>{uploadError.message}</p>
              {uploadError.correlationId ? (
                <p className="font-mono opacity-80">Referencia: {uploadError.correlationId}</p>
              ) : null}
              <div className="flex flex-wrap gap-2 pt-1">
                {uploadError.canSafeRetry && selectedFile && preliminaryResult?.ok ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={uploadMutation.isPending}
                    onClick={() => void executeUpload("retry_same_intent")}
                  >
                    <RefreshCw className="size-3.5" aria-hidden="true" />
                    Reintentar carga de forma segura
                  </Button>
                ) : null}
                {uploadError.isIdempotencyConflict && selectedFile && preliminaryResult?.ok ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={uploadMutation.isPending}
                    onClick={() => void executeUpload("fresh_after_reload")}
                  >
                    <RefreshCw className="size-3.5" aria-hidden="true" />
                    Enviar como nueva intención
                  </Button>
                ) : null}
                {uploadError.requiresReload ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void onReloadExpedient()}
                  >
                    <RefreshCw className="size-3.5" aria-hidden="true" />
                    Recargar expediente
                  </Button>
                ) : null}
              </div>
            </AlertDescription>
          </Alert>
        ) : null}

        {!staleConflictActive ? (
          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-hairline-subtle pt-3">
            <Button
              type="button"
              disabled={!canSubmit}
              onClick={() => void executeUpload("normal")}
            >
              {uploadMutation.isPending ? (
                <>
                  <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  Subiendo archivo...
                </>
              ) : hasExistingDocumentInSlot ? (
                <>
                  <RefreshCw className="size-4" aria-hidden="true" />
                  Subir nueva versión en {selectedDocType}
                </>
              ) : (
                <>
                  <Upload className="size-4" aria-hidden="true" />
                  Subir documento a {selectedDocType}
                </>
              )}
            </Button>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
