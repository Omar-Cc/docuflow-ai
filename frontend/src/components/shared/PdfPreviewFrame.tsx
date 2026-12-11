import * as React from "react";
import { FileText, ZoomIn, ZoomOut, ChevronLeft, ChevronRight } from "lucide-react";
import { Document as PdfDocument, Page as PdfPage } from "react-pdf";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ensurePdfWorkerConfigured } from "@/lib/pdf-worker";

export interface PdfPreviewFrameProps {
  /** Optional binary URL or Blob when connected to GET /api/v1/documents/{id}/content. */
  fileUrl?: string | null;
  documentLabel: string;
  pageCountHint?: number | null;
  sha256Preview?: string;
  /** Optional initial/requested page (1-based) to jump to evidence anchors. */
  targetPage?: number;
}

/**
 * React-PDF foundation wrapper configured with local Vite worker (no external CDN).
 */
export function PdfPreviewFrame(props: PdfPreviewFrameProps) {
  return (
    <PdfPreviewFrameInner
      key={`${props.fileUrl ?? "mock"}:${props.pageCountHint ?? 1}:${props.targetPage ?? 1}`}
      {...props}
    />
  );
}

function PdfPreviewFrameInner({
  fileUrl = null,
  documentLabel,
  pageCountHint = 1,
  sha256Preview,
  targetPage,
}: PdfPreviewFrameProps) {
  const [numPages, setNumPages] = React.useState<number>(pageCountHint ?? 1);
  const [currentPage, setCurrentPage] = React.useState<number>(() =>
    targetPage && targetPage >= 1 ? Math.min(targetPage, pageCountHint ?? targetPage) : 1,
  );
  const [scale, setScale] = React.useState<number>(1);
  const [renderError, setRenderError] = React.useState<string | null>(null);
  const containerRef = React.useRef<HTMLDivElement | null>(null);
  const [containerWidth, setContainerWidth] = React.useState<number>(460);

  React.useEffect(() => {
    ensurePdfWorkerConfigured();
  }, []);

  React.useEffect(() => {
    const node = containerRef.current;
    if (!node || typeof ResizeObserver === "undefined") {
      return;
    }
    const updateWidth = () => {
      const next = Math.max(240, Math.floor(node.clientWidth - 36));
      setContainerWidth(next);
    };
    updateWidth();
    const observer = new ResizeObserver(updateWidth);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  const canPrev = currentPage > 1;
  const canNext = currentPage < numPages;

  return (
    <div className="overflow-hidden rounded-xl border border-hairline bg-surface shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-hairline bg-slate-900 px-3.5 py-2.5 text-slate-100">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="size-4 text-sky-400 shrink-0" aria-hidden="true" />
          <span className="truncate text-xs font-medium text-slate-100">{documentLabel}</span>
          <Badge
            variant="secondary"
            className="border-slate-700 bg-slate-800 text-slate-300 font-mono text-[10px]"
          >
            React-PDF
          </Badge>
        </div>
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="sm"
            aria-label="Página anterior"
            disabled={!canPrev}
            onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
            className="h-7 w-7 p-0 text-slate-200 hover:bg-slate-800 hover:text-white disabled:opacity-35"
          >
            <ChevronLeft className="size-3.5" aria-hidden="true" />
          </Button>
          <span className="px-1.5 font-mono text-xs text-slate-200 tabular-nums">
            {currentPage} / {numPages}
          </span>
          <Button
            variant="ghost"
            size="sm"
            aria-label="Página siguiente"
            disabled={!canNext}
            onClick={() => setCurrentPage((p) => Math.min(numPages, p + 1))}
            className="h-7 w-7 p-0 text-slate-200 hover:bg-slate-800 hover:text-white disabled:opacity-35"
          >
            <ChevronRight className="size-3.5" aria-hidden="true" />
          </Button>
          <span className="mx-1 h-4 w-px bg-slate-700" aria-hidden="true" />
          <Button
            variant="ghost"
            size="sm"
            aria-label="Reducir zoom"
            disabled={scale <= 0.75}
            onClick={() => setScale((s) => Math.max(0.75, Number((s - 0.25).toFixed(2))))}
            className="h-7 w-7 p-0 text-slate-200 hover:bg-slate-800 hover:text-white disabled:opacity-35"
          >
            <ZoomOut className="size-3.5" aria-hidden="true" />
          </Button>
          <span className="w-10 text-center font-mono text-xs text-slate-200 tabular-nums">
            {Math.round(scale * 100)}%
          </span>
          <Button
            variant="ghost"
            size="sm"
            aria-label="Aumentar zoom"
            disabled={scale >= 1.75}
            onClick={() => setScale((s) => Math.min(1.75, Number((s + 0.25).toFixed(2))))}
            className="h-7 w-7 p-0 text-slate-200 hover:bg-slate-800 hover:text-white disabled:opacity-35"
          >
            <ZoomIn className="size-3.5" aria-hidden="true" />
          </Button>
        </div>
      </div>

      <div
        ref={containerRef}
        className="flex min-h-[300px] max-h-[620px] flex-col items-center justify-start overflow-auto bg-slate-200/70 p-4"
      >
        {fileUrl && !renderError ? (
          <React.Suspense
            fallback={
              <p className="text-sm text-ink-muted py-12" role="status">
                Renderizando documento PDF...
              </p>
            }
          >
            <div className="rounded-md bg-white shadow-md ring-1 ring-slate-900/10 overflow-hidden">
              <PdfDocument
                key={fileUrl}
                file={fileUrl}
                suspense={false}
                onLoadSuccess={({ numPages: loaded }) => {
                  setNumPages(loaded);
                  setCurrentPage((prev) => Math.min(prev, loaded));
                  setRenderError(null);
                }}
                onLoadError={(err) => {
                  setRenderError(
                    err.message ||
                      "No se pudo renderizar el documento PDF. El archivo puede estar dañado.",
                  );
                }}
                loading={
                  <p className="p-8 text-sm text-ink-muted" role="status">
                    Renderizando documento PDF...
                  </p>
                }
              >
                <PdfPage
                  pageNumber={currentPage}
                  width={Math.round(containerWidth * scale)}
                  suspense={false}
                  renderAnnotationLayer={false}
                  renderTextLayer={false}
                />
              </PdfDocument>
            </div>
          </React.Suspense>
        ) : fileUrl && renderError ? (
          <div
            role="alert"
            className="w-full max-w-md rounded-xl border border-red-200 bg-red-50/95 p-5 text-left text-red-950 space-y-2 shadow-xs"
          >
            <p className="font-display text-sm font-semibold">
              No se pudo mostrar el documento PDF
            </p>
            <p className="text-xs leading-relaxed opacity-90">{renderError}</p>
            <p className="text-xs opacity-75">
              Puedes intentar descargar el archivo original o verificar si el PDF está dañado.
            </p>
          </div>
        ) : (
          <div className="w-full max-w-md rounded-xl border border-hairline bg-surface p-6 text-left shadow-sm space-y-3">
            <div className="flex items-center justify-between gap-2">
              <Badge variant="mock">VISTA PREVIA MOCK</Badge>
              <span className="font-mono text-[11px] text-ink-muted">Máx. 10 MB / 10 pp.</span>
            </div>
            <p className="font-display text-sm font-semibold text-ink">{documentLabel}</p>
            <p className="text-xs text-ink-secondary leading-relaxed">
              {renderError ??
                "Visor React-PDF inicializado con worker local de Vite. En vistas operativas consume el contenido binario autenticado del servidor."}
            </p>
            {sha256Preview ? (
              <div className="rounded-md bg-surface-subtle px-2.5 py-1.5 font-mono text-[11px] text-ink-muted break-all">
                SHA-256: {sha256Preview}
              </div>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}
