import * as React from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { EmptyState } from "./EmptyState";
import { ErrorState } from "./ErrorState";
import { LoadingState } from "./LoadingState";

export interface DataTableColumn<T> {
  id: string;
  header: string;
  cell: (row: T) => React.ReactNode;
  align?: "left" | "right";
  className?: string;
}

export interface DataTableProps<T> {
  columns: DataTableColumn<T>[];
  data: T[];
  getRowKey: (row: T) => string;
  caption?: string;
  isLoading?: boolean;
  error?: unknown;
  onRetry?: () => void;
  emptyTitle?: string;
  emptyDescription?: string;
  emptyAction?: React.ReactNode;
  onRowClick?: (row: T) => void;
}

export function DataTable<T>({
  columns,
  data,
  getRowKey,
  caption,
  isLoading = false,
  error,
  onRetry,
  emptyTitle = "Sin registros disponibles",
  emptyDescription = "No se encontraron elementos que coincidan con los filtros actuales.",
  emptyAction,
  onRowClick,
}: DataTableProps<T>) {
  if (isLoading) {
    return <LoadingState variant="table" label="Cargando tabla administrativa..." />;
  }

  if (error) {
    return <ErrorState error={error} onRetry={onRetry} />;
  }

  if (data.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} action={emptyAction} />;
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-hairline/90 bg-surface shadow-xs">
      <Table aria-label={caption}>
        <TableHeader>
          <TableRow className="hover:bg-transparent">
            {columns.map((col) => (
              <TableHead key={col.id} className={col.align === "right" ? "text-right" : undefined}>
                {col.header}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((row) => (
            <TableRow
              key={getRowKey(row)}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
              tabIndex={onRowClick ? 0 : undefined}
              onKeyDown={
                onRowClick
                  ? (event) => {
                      if (event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        onRowClick(row);
                      }
                    }
                  : undefined
              }
              className={
                onRowClick
                  ? "cursor-pointer focus-visible:outline-none focus-visible:bg-brand-50/70"
                  : undefined
              }
            >
              {columns.map((col) => (
                <TableCell
                  key={col.id}
                  className={`${col.align === "right" ? "text-right" : ""} ${col.className ?? ""}`}
                >
                  {col.cell(row)}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {caption ? (
        <div className="border-t border-hairline-subtle bg-surface-subtle/50 px-4 py-3 text-xs leading-relaxed text-ink-muted sm:px-5">
          {caption}
        </div>
      ) : null}
    </div>
  );
}
