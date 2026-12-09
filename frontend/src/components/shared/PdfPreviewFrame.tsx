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
}

/**
 * React-PDF foundation wrapper configured with local Vite worker (no external CDN).
 * In IMP-006 foundation mode without a live PDF file, displays an architectural document sheet
 * clearly marked as MOCK / DESARROLLO while keeping the React-PDF renderer ready for IMP-012/IMP-018.
 */
export function PdfPreviewFrame({
  fileUrl = null,
  documentLabel,
  pageCountHint = 1,
  sha256Preview,
}: PdfPreviewFrameProps) {
  const [numPages, setNumPages] = React.useState<number>(pageCountHint ?? 1);
  const [currentPage, setCurrentPage] = React.useState<number>(1);
  const [scale, setScale] = React.useState<number>(1);
  const [renderError, setRenderError] = React.useState<string | null>(null);

  React.useEffect(() => {
    ensurePdfWorkerConfigured();
  }, []);

  const canPrev = currentPage > 1;
  const canNext = currentPage < numPages;

  return (
    <div className="overflow-hidden rounded-lg border border-hairline bg-surface">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-hairline bg-surface-subtle px-4 py-2.5">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="size-4 text-brand-700 shrink-0" aria-hidden="true" />
          <span className="truncate text-sm font-medium text-ink">{documentLabel}</span>
          <Badge variant="secondary" className="font-mono text-[11px]">
            React-PDF
          </Badge>
        </div>
        <div className="flex items-center gap-1.5">
          <Button
            variant="outline"
            size="sm"
            aria-label="Página anterior"
            disabled={!canPrev}
            onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
          >
            <ChevronLeft className="size-3.5" aria-hidden="true" />
          </Button>
          <span className="px-2 font-mono text-xs text-ink-secondary tabular-nums">
            {currentPage} / {numPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            aria-label="Página siguiente"
            disabled={!canNext}
            onClick={() => setCurrentPage((p) => Math.min(numPages, p + 1))}
          >
            <ChevronRight className="size-3.5" aria-hidden="true" />
          </Button>
          <Button
            variant="outline"
            size="sm"
            aria-label="Reducir zoom"
            disabled={scale <= 0.75}
            onClick={() => setScale((s) => Math.max(0.75, Number((s - 0.25).toFixed(2))))}
          >
            <ZoomOut className="size-3.5" aria-hidden="true" />
          </Button>
          <span className="w-11 text-center font-mono text-xs text-ink-secondary tabular-nums">
            {Math.round(scale * 100)}%
          </span>
          <Button
            variant="outline"
            size="sm"
            aria-label="Aumentar zoom"
            disabled={scale >= 1.75}
            onClick={() => setScale((s) => Math.min(1.75, Number((s + 0.25).toFixed(2))))}
          >
            <ZoomIn className="size-3.5" aria-hidden="true" />
          </Button>
        </div>
      </div>

      <div className="flex min-h-[280px] flex-col items-center justify-center bg-slate-100/80 p-6">
        {fileUrl && !renderError ? (
          <PdfDocument
            file={fileUrl}
            onLoadSuccess={({ numPages: loaded }) => {
              setNumPages(loaded);
              setRenderError(null);
            }}
            onLoadError={(err) => {
              setRenderError(err.message || "No se pudo renderizar el documento PDF.");
            }}
            loading={
              <p className="text-sm text-ink-muted" role="status">
                Renderizando documento con PDF.js...
              </p>
            }
          >
            <PdfPage
              pageNumber={currentPage}
              scale={scale}
              renderAnnotationLayer={false}
              renderTextLayer={false}
            />
          </PdfDocument>
        ) : (
          <div className="w-full max-w-md rounded-md border border-hairline bg-surface p-6 text-left shadow-sm space-y-3">
            <div className="flex items-center justify-between gap-2">
              <Badge variant="mock">VISTA PREVIA MOCK</Badge>
              <span className="font-mono text-[11px] text-ink-muted">Máx. D12: 10 MB / 10 pp.</span>
            </div>
            <p className="font-display text-sm font-semibold text-ink">{documentLabel}</p>
            <p className="text-xs text-ink-secondary leading-relaxed">
              {renderError ??
                "Visor React-PDF inicializado con worker local de Vite. En IMP-012 e IMP-018 consumirá el stream binario autenticado de GET /api/v1/documents/{id}/content."}
            </p>
            {sha256Preview ? (
              <div className="rounded bg-surface-subtle px-2.5 py-1.5 font-mono text-[11px] text-ink-muted break-all">
                SHA-256: {sha256Preview}
              </div>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}
