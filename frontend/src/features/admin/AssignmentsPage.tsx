import {
  DataTable,
  PageHeader,
  RoleGuard,
  StatusBadge,
  type DataTableColumn,
} from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { MOCK_UNASSIGNED_QUEUE } from "@/fixtures/mock-contracts";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import type { AssignmentQueueItem } from "@/types/contracts";

export function AssignmentsPage() {
  const columns: DataTableColumn<AssignmentQueueItem>[] = [
    {
      id: "code",
      header: "Código",
      cell: (item) => (
        <div>
          <span className="font-mono font-semibold text-brand-800">{item.code}</span>
          <span className="block font-mono text-[11px] text-ink-muted">
            ETag {buildStrongEtag(item.version)}
          </span>
        </div>
      ),
    },
    {
      id: "procedureCode",
      header: "Trámite",
      cell: (item) => (
        <Badge variant="outline" className="font-mono">
          {item.procedureCode}
        </Badge>
      ),
    },
    {
      id: "state",
      header: "Estado público",
      cell: (item) => <StatusBadge state={item.state} />,
    },
    {
      id: "updatedAt",
      header: "Actualizado (Lima)",
      cell: (item) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(item.updatedAt)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="D04 · E08 · Placeholder IMP-027"
        title="Cola operativa sin asignar"
        description="Proyección mínima GET /api/v1/expedients?assignmentState=UNASSIGNED (AssignmentQueuePage) separada del detalle documental. La reasignación auditada PATCH /api/v1/expedients/{id}/assignment (If-Match + Idempotency-Key) se implementará en IMP-027."
        badge={<Badge variant="mock">PLACEHOLDER IMP-027</Badge>}
      />

      <RoleGuard
        allowedRoles={["ADMINISTRADOR"]}
        resourceLabel="Cola sin asignar (/admin/assignments)"
      >
        <DataTable
          columns={columns}
          data={MOCK_UNASSIGNED_QUEUE}
          getRowKey={(row) => row.id}
          caption="Vista administrativa mínima: la gestión de asignación no habilita acceso al contenido documental de expedientes no asignados."
        />
      </RoleGuard>
    </div>
  );
}
