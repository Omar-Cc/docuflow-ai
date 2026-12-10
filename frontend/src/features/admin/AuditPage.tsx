import { DataTable, PageHeader, RoleGuard, type DataTableColumn } from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { MOCK_AUDIT_E09 } from "@/fixtures/mock-contracts";
import { formatLimaDateTime } from "@/lib/formatters";
import type { AuditItem } from "@/types/contracts";

export function AuditPage() {
  const columns: DataTableColumn<AuditItem>[] = [
    {
      id: "occurredAt",
      header: "Instante (Lima)",
      cell: (a) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(a.occurredAt)}
        </span>
      ),
    },
    {
      id: "action",
      header: "Acción",
      cell: (a) => <span className="font-mono text-xs font-semibold text-ink">{a.action}</span>,
    },
    {
      id: "actorKind",
      header: "Tipo actor",
      cell: (a) => (
        <Badge variant="secondary" className="font-mono text-[11px]">
          {a.actorKind}
        </Badge>
      ),
    },
    {
      id: "outcome",
      header: "Resultado",
      cell: (a) => <Badge variant="success">{a.outcome}</Badge>,
    },
    {
      id: "correlationId",
      header: "Correlation ID",
      cell: (a) => <span className="font-mono text-[11px] text-ink-muted">{a.correlationId}</span>,
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="RN-020 · E09 · Placeholder IMP-027"
        title="Auditoría transaccional"
        description="Consulta administrativa GET /api/v1/audit con filtros por correlationId, action y rango temporal. En IMP-006 muestra únicamente registros sintéticos sanitizados."
        badge={<Badge variant="mock">PLACEHOLDER IMP-027</Badge>}
      />

      <RoleGuard allowedRoles={["ADMINISTRADOR"]} resourceLabel="Auditoría general (/admin/audit)">
        <DataTable
          columns={columns}
          data={MOCK_AUDIT_E09}
          getRowKey={(a) => a.id}
          caption="Auditoría general E09 restringida exclusivamente a ADMINISTRADOR."
        />
      </RoleGuard>
    </div>
  );
}
