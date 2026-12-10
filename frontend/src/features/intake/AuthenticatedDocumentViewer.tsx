import * as React from "react";
import {
  AlertCircle,
  Download,
  FileImage,
  FileText,
  Loader2,
  RefreshCw,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { isApiError } from "@/api/errors";
import { PdfPreviewFrame } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/features/identity/auth-context";
import { formatFileSize, formatLimaDateTime } from "@/lib/formatters";
import type { DocumentListItem, DocumentMediaType } from "@/types/contracts";
import { ALLOWED_DOCUMENT_MIME_SET, DOCUMENT_SLOT_METADATA, MEDIA_TYPE_LABELS } from "./constants";
import { mapIntakeApiError } from "./errors";

export interface AuthenticatedDocumentViewerProps {
  document: DocumentListItem | null;
  targetPage?: number;
  onClose?: () => void;
}

interface ViewerState {
  status: "idle" | "loading" | "ready" | "error";
  blobUrl: string | null;
  mediaType: DocumentMediaType | null;
  errorTitle: string | null;
  errorMessage: string | null;
  correlationId: string | null;
  canRetry: boolean;
}

const INITIAL_VIEWER_STATE: ViewerState = {
  status: "idle",
  blobUrl: null,
  mediaType: null,
  errorTitle: null,
  errorMessage: null,
  correlationId: null,
  canRetry: false,
};

/**
 * Authenticated original document viewer:
 * - Fetches binary strictly through apiClient.getDocumentContent() with Authorization: Bearer.
 * - Never constructs public storage URLs or embeds JWT in query strings/links.
 * - Rejects HTML or any media type outside PDF/JPEG/PNG.
 * - Revokes every Blob URL on document switch, close, unmount, or session change/logout.
 * - Cancels in-flight requests and discards late responses cleanly.
 */
export function AuthenticatedDocumentViewer({
  document: selectedDoc,
  targetPage,
  onClose,
}: AuthenticatedDocumentViewerProps) {
  const { isAuthenticated, sessionEpoch } = useAuth();
  const [reloadCounter, setReloadCounter] = React.useState<number>(0);

  if (!selectedDoc || !isAuthenticated) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Visor autenticado de originales</CardTitle>
          <CardDescription>
            Selecciona cualquier documento adjunto o versión histórica para inspeccionar su archivo
            original de forma segura.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex min-h-[260px] flex-col items-center justify-center rounded-md border border-dashed border-hairline-strong bg-surface-subtle p-6 text-center space-y-2">
            <FileText className="size-8 text-ink-muted" aria-hidden="true" />
            <p className="text-sm font-medium text-ink">Ningún documento seleccionado</p>
            <p className="max-w-sm text-xs text-ink-secondary">
              Haz clic en <strong>Ver original</strong> sobre un requisito del checklist o en el
              historial de versiones.
            </p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <AuthenticatedDocumentViewerContent
      key={`${selectedDoc.id}:${sessionEpoch}:${reloadCounter}`}
      document={selectedDoc}
      targetPage={targetPage}
      onClose={onClose}
      onRetry={() => setReloadCounter((c) => c + 1)}
    />
  );
}

function AuthenticatedDocumentViewerContent({
  document: selectedDoc,
  targetPage,
  onClose,
  onRetry,
}: {
  document: DocumentListItem;
  targetPage?: number;
  onClose?: () => void;
  onRetry: () => void;
}) {
  const { apiClient } = useAuth();
  const [state, setState] = React.useState<ViewerState>({
    ...INITIAL_VIEWER_STATE,
    status: "loading",
  });
  const [imageScale, setImageScale] = React.useState<number>(1);
  const [imageRenderError, setImageRenderError] = React.useState<string | null>(null);

  const activeBlobUrlRef = React.useRef<string | null>(null);

  const revokeActiveBlobUrl = React.useCallback(() => {
    if (activeBlobUrlRef.current) {
      URL.revokeObjectURL(activeBlobUrlRef.current);
      activeBlobUrlRef.current = null;
    }
  }, []);

  React.useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;

    void apiClient
      .getDocumentContent(selectedDoc.id, { signal: controller.signal })
      .then(({ data: rawBlob }) => {
        if (cancelled || controller.signal.aborted) {
          return;
        }

        if (rawBlob.size <= 0) {
          setState({
            status: "error",
            blobUrl: null,
            mediaType: null,
            errorTitle: "Contenido documental vacío",
            errorMessage: "El servidor devolvió un archivo vacío y no puede visualizarse.",
            correlationId: null,
            canRetry: true,
          });
          return;
        }

        const normalizedType = rawBlob.type.split(";")[0]?.trim().toLowerCase() ?? "";
        if (
          normalizedType !== "" &&
          normalizedType !== "application/octet-stream" &&
          !ALLOWED_DOCUMENT_MIME_SET.has(normalizedType)
        ) {
          setState({
            status: "error",
            blobUrl: null,
            mediaType: null,
            errorTitle: "Tipo de contenido bloqueado por seguridad",
            errorMessage:
              "El archivo recibido no corresponde a un formato visualizable seguro (PDF, JPG o PNG).",
            correlationId: null,
            canRetry: false,
          });
          return;
        }

        const safeMediaType: DocumentMediaType = ALLOWED_DOCUMENT_MIME_SET.has(normalizedType)
          ? (normalizedType as DocumentMediaType)
          : selectedDoc.mediaType;

        const safeBlob =
          rawBlob.type === safeMediaType ? rawBlob : new Blob([rawBlob], { type: safeMediaType });
        const objectUrl = URL.createObjectURL(safeBlob);

        if (cancelled || controller.signal.aborted) {
          URL.revokeObjectURL(objectUrl);
          return;
        }

        activeBlobUrlRef.current = objectUrl;
        setState({
          status: "ready",
          blobUrl: objectUrl,
          mediaType: safeMediaType,
          errorTitle: null,
          errorMessage: null,
          correlationId: null,
          canRetry: false,
        });
      })
      .catch((error: unknown) => {
        if (cancelled || controller.signal.aborted) {
          return;
        }
        if (isApiError(error) && error.isAborted) {
          return;
        }
        const mapped = mapIntakeApiError(error, "content");
        setState({
          status: "error",
          blobUrl: null,
          mediaType: null,
          errorTitle: mapped.title,
          errorMessage: mapped.message,
          correlationId: mapped.correlationId,
          canRetry: mapped.canSafeRetry || mapped.status === 503,
        });
      });

    return () => {
      cancelled = true;
      controller.abort();
      revokeActiveBlobUrl();
    };
  }, [apiClient, revokeActiveBlobUrl, selectedDoc.id, selectedDoc.mediaType]);

  const handleDownloadOriginal = () => {
    if (!state.blobUrl) {
      return;
    }
    const anchor = window.document.createElement("a");
    anchor.href = state.blobUrl;
    anchor.download = selectedDoc.originalName;
    anchor.rel = "noopener noreferrer";
    window.document.body.appendChild(anchor);
    anchor.click();
    window.document.body.removeChild(anchor);
  };

  const slotLabel = DOCUMENT_SLOT_METADATA[selectedDoc.docType].label;

  return (
    <Card aria-label={`Visor de ${selectedDoc.originalName}`}>
      <CardHeader className="space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0 space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="outline" className="font-mono">
                {selectedDoc.docType}
              </Badge>
              <Badge variant={selectedDoc.active ? "success" : "secondary"}>
                v{selectedDoc.version} · {selectedDoc.active ? "Vigente" : "Versión anterior"}
              </Badge>
            </div>
            <CardTitle className="text-base break-words">{selectedDoc.originalName}</CardTitle>
            <CardDescription>
              {slotLabel} · {MEDIA_TYPE_LABELS[selectedDoc.mediaType]} ·{" "}
              {formatFileSize(selectedDoc.sizeBytes)}
              {selectedDoc.pages !== null ? ` · ${selectedDoc.pages} pág.` : ""} · Subido el{" "}
              {formatLimaDateTime(selectedDoc.uploadedAt)}
            </CardDescription>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {state.status === "ready" && state.blobUrl ? (
              <Button variant="outline" size="sm" onClick={handleDownloadOriginal}>
                <Download className="size-3.5" aria-hidden="true" />
                Descargar original
              </Button>
            ) : null}
            {onClose ? (
              <Button
                variant="ghost"
                size="icon"
                aria-label="Cerrar visor documental"
                onClick={onClose}
              >
                <X className="size-4" aria-hidden="true" />
              </Button>
            ) : null}
          </div>
        </div>

        <p className="rounded bg-surface-subtle px-2.5 py-1 font-mono text-[11px] text-ink-muted break-all">
          Huella SHA-256: {selectedDoc.sha256}
        </p>
      </CardHeader>

      <CardContent>
        {state.status === "loading" ? (
          <div
            role="status"
            className="flex min-h-[280px] flex-col items-center justify-center gap-3 rounded-lg border border-hairline bg-surface-subtle p-6"
          >
            <Loader2 className="size-6 animate-spin text-brand-700" aria-hidden="true" />
            <p className="text-sm text-ink-secondary">
              Recuperando archivo original autenticado...
            </p>
          </div>
        ) : state.status === "error" ? (
          <Alert variant="destructive" role="alert">
            <AlertCircle className="size-4" aria-hidden="true" />
            <AlertTitle>{state.errorTitle ?? "No se pudo abrir el documento"}</AlertTitle>
            <AlertDescription className="space-y-2">
              <p>{state.errorMessage}</p>
              {state.correlationId ? (
                <p className="font-mono text-xs opacity-80">Referencia: {state.correlationId}</p>
              ) : null}
              {state.canRetry ? (
                <div className="pt-1">
                  <Button type="button" variant="outline" size="sm" onClick={onRetry}>
                    <RefreshCw className="size-3.5" aria-hidden="true" />
                    Reintentar carga
                  </Button>
                </div>
              ) : null}
            </AlertDescription>
          </Alert>
        ) : state.status === "ready" && state.blobUrl ? (
          state.mediaType === "application/pdf" ? (
            <PdfPreviewFrame
              fileUrl={state.blobUrl}
              documentLabel={selectedDoc.originalName}
              pageCountHint={selectedDoc.pages ?? 1}
              sha256Preview={selectedDoc.sha256}
              targetPage={targetPage}
            />
          ) : (
            <div className="overflow-hidden rounded-lg border border-hairline bg-surface">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-hairline bg-surface-subtle px-4 py-2.5">
                <div className="flex items-center gap-2 min-w-0">
                  <FileImage className="size-4 text-brand-700 shrink-0" aria-hidden="true" />
                  <span className="truncate text-sm font-medium text-ink">
                    {selectedDoc.originalName}
                  </span>
                  <Badge variant="secondary" className="font-mono text-[11px]">
                    {state.mediaType === "image/png" ? "PNG" : "JPEG"}
                  </Badge>
                </div>
                <div className="flex items-center gap-1.5">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    aria-label="Reducir zoom de imagen"
                    disabled={imageScale <= 0.75}
                    onClick={() =>
                      setImageScale((s) => Math.max(0.75, Number((s - 0.25).toFixed(2))))
                    }
                  >
                    <ZoomOut className="size-3.5" aria-hidden="true" />
                  </Button>
                  <span className="w-11 text-center font-mono text-xs text-ink-secondary tabular-nums">
                    {Math.round(imageScale * 100)}%
                  </span>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    aria-label="Aumentar zoom de imagen"
                    disabled={imageScale >= 1.75}
                    onClick={() =>
                      setImageScale((s) => Math.min(1.75, Number((s + 0.25).toFixed(2))))
                    }
                  >
                    <ZoomIn className="size-3.5" aria-hidden="true" />
                  </Button>
                </div>
              </div>

              <div className="flex min-h-[280px] max-h-[540px] items-center justify-center overflow-auto bg-slate-100/80 p-4">
                {imageRenderError ? (
                  <div
                    role="alert"
                    className="w-full max-w-md rounded-md border border-red-200 bg-red-50 p-4 text-xs text-red-950 space-y-1"
                  >
                    <p className="font-semibold">No se pudo visualizar la imagen</p>
                    <p>{imageRenderError}</p>
                  </div>
                ) : (
                  <img
                    src={state.blobUrl}
                    alt={`Vista previa autenticada de ${selectedDoc.originalName}`}
                    style={{
                      transform: `scale(${imageScale})`,
                      transformOrigin: "center top",
                    }}
                    className="max-w-full rounded border border-hairline bg-white shadow-xs transition-transform"
                    onError={() =>
                      setImageRenderError(
                        "La imagen recibida está dañada o no puede renderizarse en el navegador.",
                      )
                    }
                  />
                )}
              </div>
            </div>
          )
        ) : null}
      </CardContent>
    </Card>
  );
}
