import { DataTable, PageHeader, RoleGuard, type DataTableColumn } from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { MOCK_NOTIFICATIONS_E05, MOCK_RPA_JOBS_E06 } from "@/fixtures/mock-contracts";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import type { NotificationListItem, RpaJobListItem } from "@/types/contracts";

export function AutomationCenterPage() {
  const rpaColumns: DataTableColumn<RpaJobListItem>[] = [
    {
      id: "expedientCode",
      header: "Expediente",
      cell: (job) => (
        <div>
          <span className="font-mono font-semibold text-brand-800">{job.expedientCode}</span>
          <span className="block font-mono text-[11px] text-ink-muted">
            ETag {buildStrongEtag(job.version)}
          </span>
        </div>
      ),
    },
    {
      id: "status",
      header: "Estado RPA (D05)",
      cell: (job) => (
        <Badge
          variant={
            job.status === "SUCCEEDED"
              ? "success"
              : job.status === "UNCERTAIN" || job.status === "FAILED"
                ? "destructive"
                : "secondary"
          }
        >
          {job.status}
        </Badge>
      ),
    },
    {
      id: "mode",
      header: "Modo / Intento",
      cell: (job) => (
        <span className="font-mono text-xs text-ink-secondary">
          {job.mode ?? "—"} · #{job.attemptNo ?? 0}
        </span>
      ),
    },
    {
      id: "updatedAt",
      header: "Actualizado (Lima)",
      cell: (job) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(job.updatedAt)}
        </span>
      ),
    },
  ];

  const notifColumns: DataTableColumn<NotificationListItem>[] = [
    {
      id: "workflow",
      header: "Workflow",
      cell: (n) => (
        <Badge variant="outline" className="font-mono">
          {n.workflow}
        </Badge>
      ),
    },
    {
      id: "status",
      header: "Estado Resend (D16)",
      cell: (n) => (
        <Badge variant={n.status === "ACCEPTED" ? "success" : "warning"}>{n.status}</Badge>
      ),
    },
    {
      id: "updatedAt",
      header: "Última actualización (Lima)",
      cell: (n) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(n.updatedAt)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="MOD-07 / MOD-08 · Placeholder IMP-026"
        title="Centro de automatización RPA y notificaciones"
        description="Supervisión administrativa de cola UiPath Attended (GET /api/v1/rpa/jobs, E06) y estado de notificaciones n8n + Resend Email API (E05 / D16). Sin llamadas a UiPath ni Resend en IMP-006."
        badge={<Badge variant="mock">PLACEHOLDER IMP-026</Badge>}
      />

      <RoleGuard
        allowedRoles={["ADMINISTRADOR"]}
        resourceLabel="Centro de automatización RPA (/automation)"
      >
        <div className="grid gap-6 xl:grid-cols-12">
          <div className="xl:col-span-7 space-y-3">
            <h2 className="font-display text-base font-semibold text-ink">
              Cola RPA sintética (E06)
            </h2>
            <DataTable
              columns={rpaColumns}
              data={MOCK_RPA_JOBS_E06}
              getRowKey={(j) => j.id}
              caption="El reintento manual POST /api/v1/rpa/jobs/{id}/retry (con If-Match e Idempotency-Key) exige modo RECONCILE ante UNCERTAIN y se integrará en IMP-026."
            />
          </div>

          <div className="xl:col-span-5 space-y-4">
            <h2 className="font-display text-base font-semibold text-ink">
              Notificaciones Resend/n8n (E05)
            </h2>
            <DataTable
              columns={notifColumns}
              data={MOCK_NOTIFICATIONS_E05}
              getRowKey={(n) => n.id}
            />
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Aislamiento de secretos (D16)</CardTitle>
                <CardDescription className="text-xs">
                  El frontend jamás recibe <code className="font-mono">RESEND_API_KEY</code>,{" "}
                  <code className="font-mono">UIPATH_API_TOKEN</code> ni{" "}
                  <code className="font-mono">N8N_API_TOKEN</code>.
                </CardDescription>
              </CardHeader>
              <CardContent className="text-xs text-ink-secondary">
                Las operaciones de callback técnico quedan excluidas del cliente navegador.
              </CardContent>
            </Card>
          </div>
        </div>
      </RoleGuard>
    </div>
  );
}
