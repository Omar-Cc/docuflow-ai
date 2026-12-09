import { DataTable, PageHeader, RoleGuard, type DataTableColumn } from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { MOCK_USERS_E07 } from "@/fixtures/mock-contracts";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import { HUMAN_ROLE_LABELS, type UserAdminView } from "@/types/contracts";

export function UsersPage() {
  const columns: DataTableColumn<UserAdminView>[] = [
    {
      id: "login",
      header: "Cuenta",
      cell: (u) => (
        <div>
          <p className="font-medium text-ink">{u.displayName}</p>
          <p className="font-mono text-xs text-ink-muted">{u.login}</p>
        </div>
      ),
    },
    {
      id: "role",
      header: "Rol vigente",
      cell: (u) => <Badge variant="outline">{HUMAN_ROLE_LABELS[u.role]}</Badge>,
    },
    {
      id: "isActive",
      header: "Estado",
      cell: (u) =>
        u.isActive ? (
          <Badge variant="success">Activo</Badge>
        ) : (
          <Badge variant="destructive">Inactivo</Badge>
        ),
    },
    {
      id: "version",
      header: "ETag",
      cell: (u) => (
        <span className="font-mono text-xs text-ink-secondary">{buildStrongEtag(u.version)}</span>
      ),
    },
    {
      id: "createdAt",
      header: "Alta (Lima)",
      cell: (u) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(u.createdAt)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="MOD-11 · E07 · Placeholder IMP-027"
        title="Administración de usuarios"
        description="Representación contractual de GET /api/v1/users (UserAdminView sin hashes, contraseñas ni tokens). El alta y actualización versionada con If-Match se implementarán en IMP-027."
        badge={<Badge variant="mock">PLACEHOLDER IMP-027</Badge>}
      />

      <RoleGuard
        allowedRoles={["ADMINISTRADOR"]}
        resourceLabel="Gestión de usuarios (/admin/users)"
      >
        <DataTable
          columns={columns}
          data={MOCK_USERS_E07}
          getRowKey={(u) => u.id}
          caption="Fixtures sintéticos sin PII real. La desactivación o cambio de rol surte efecto desde la siguiente solicitud en backend (D03)."
        />
      </RoleGuard>
    </div>
  );
}
