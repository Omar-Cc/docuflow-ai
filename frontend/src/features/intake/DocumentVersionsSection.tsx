import * as React from "react";
import { ChevronLeft, ChevronRight, Eye, History } from "lucide-react";
import { DataTable, type DataTableColumn } from "@/components/shared";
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
import { formatFileSize, formatLimaDateTime } from "@/lib/formatters";
import type { DocumentListItem, DocumentType } from "@/types/contracts";
import { DOCUMENT_SLOT_METADATA, MEDIA_TYPE_LABELS } from "./constants";
import { useExpedientDocumentsQuery } from "./hooks";

export interface DocumentVersionsSectionProps {
  expedientId: string;
  requiredDocuments: readonly DocumentType[];
  initialSlotFilter: DocumentType | "ALL";
  onSlotFilterChange: (slot: DocumentType | "ALL") => void;
  selectedDocumentId?: string | null;
  onInspectDocument: (doc: DocumentListItem) => void;
}

export function DocumentVersionsSection({
  expedientId,
  requiredDocuments,
  initialSlotFilter,
  onSlotFilterChange,
  selectedDocumentId,
  onInspectDocument,
}: DocumentVersionsSectionProps) {
  const [cursorStack, setCursorStack] = React.useState<(string | undefined)[]>([undefined]);
  const currentCursor = cursorStack[cursorStack.length - 1];

  // Reset pagination whenever filter changes
  const handleFilterChange = (next: DocumentType | "ALL") => {
    setCursorStack([undefined]);
    onSlotFilterChange(next);
  };

  const versionsQuery = useExpedientDocumentsQuery(expedientId, {
    includeVersions: true,
    docType: initialSlotFilter === "ALL" ? undefined : initialSlotFilter,
    cursor: currentCursor,
    limit: 25,
  });

  const items = versionsQuery.data?.items ?? [];
  const nextCursor = versionsQuery.data?.nextCursor ?? null;

  const columns: DataTableColumn<DocumentListItem>[] = [
    {
      id: "docType",
      header: "Requisito",
      cell: (doc) => (
        <div className="space-y-0.5">
          <Badge variant="outline" className="font-mono">
            {doc.docType}
          </Badge>
          <span className="block text-xs text-ink-muted">
            {DOCUMENT_SLOT_METADATA[doc.docType].label}
          </span>
        </div>
      ),
    },
    {
      id: "file",
      header: "Archivo y versión",
      cell: (doc) => (
        <div className="space-y-0.5">
          <p className="font-medium text-ink break-words">{doc.originalName}</p>
          <p className="font-mono text-[11px] text-ink-muted">
            v{doc.version} · {MEDIA_TYPE_LABELS[doc.mediaType]} · {formatFileSize(doc.sizeBytes)}
            {doc.pages !== null ? ` · ${doc.pages} pág.` : ""}
          </p>
        </div>
      ),
    },
    {
      id: "uploadedAt",
      header: "Fecha de carga",
      cell: (doc) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(doc.uploadedAt)}
        </span>
      ),
    },
    {
      id: "active",
      header: "Estado",
      cell: (doc) =>
        doc.active ? (
          <Badge variant="success">Vigente</Badge>
        ) : (
          <Badge variant="secondary">Versión anterior</Badge>
        ),
    },
    {
      id: "actions",
      header: "Original",
      align: "right",
      cell: (doc) => (
        <Button
          type="button"
          variant={selectedDocumentId === doc.id ? "default" : "outline"}
          size="sm"
          onClick={() => onInspectDocument(doc)}
        >
          <Eye className="size-3.5" aria-hidden="true" />
          Ver original
        </Button>
      ),
    },
  ];

  return (
    <Card>
      <CardHeader className="space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <History className="size-4 text-brand-700" aria-hidden="true" />
              Historial de versiones documentales
            </CardTitle>
            <CardDescription>
              Cada sustitución crea una nueva versión sin eliminar ni sobrescribir los archivos
              originales previos.
            </CardDescription>
          </div>

          <div className="w-full sm:w-64">
            <Select
              value={initialSlotFilter}
              onValueChange={(v) => handleFilterChange(v as DocumentType | "ALL")}
            >
              <SelectTrigger aria-label="Filtrar historial de versiones por requisito">
                <SelectValue placeholder="Filtrar por requisito" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="ALL">Todos los requisitos</SelectItem>
                {requiredDocuments.map((docType) => (
                  <SelectItem key={docType} value={docType}>
                    {docType} — {DOCUMENT_SLOT_METADATA[docType].label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        <DataTable
          columns={columns}
          data={items}
          getRowKey={(doc) => doc.id}
          isLoading={versionsQuery.isLoading}
          error={versionsQuery.error}
          onRetry={() => void versionsQuery.refetch()}
          emptyTitle="Sin versiones documentales registradas"
          emptyDescription={
            initialSlotFilter === "ALL"
              ? "Todavía no se han adjuntado documentos en este expediente."
              : `No existen versiones cargadas para ${initialSlotFilter} (${DOCUMENT_SLOT_METADATA[initialSlotFilter].label}).`
          }
        />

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
      </CardContent>
    </Card>
  );
}
