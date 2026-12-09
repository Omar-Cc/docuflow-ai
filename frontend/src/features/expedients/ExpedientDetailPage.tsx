import { Link } from "@tanstack/react-router";
import { ArrowLeft, CheckCircle2, Clock, FileText, Mail, ShieldAlert } from "lucide-react";
import {
  DataTable,
  EmptyState,
  PageHeader,
  PdfPreviewFrame,
  StatusBadge,
  type DataTableColumn,
} from "@/components/shared";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  MOCK_DOCUMENTS_E02,
  MOCK_EXPEDIENTS,
  MOCK_EXTRACTIONS_E04,
  MOCK_HISTORY,
  MOCK_NOTIFICATIONS_E05,
  MOCK_VALIDATION_SNAPSHOT,
} from "@/fixtures/mock-contracts";
import {
  buildStrongEtag,
  formatFileSize,
  formatLimaDateTime,
  formatPenDecimalString,
} from "@/lib/formatters";
import type { DocumentListItem, Finding, NotificationListItem } from "@/types/contracts";

export interface ExpedientDetailPageProps {
  expedientId: string;
}

export function ExpedientDetailPage({ expedientId }: ExpedientDetailPageProps) {
  const expedient = MOCK_EXPEDIENTS.find((e) => e.id === expedientId);

  if (!expedient) {
    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" asChild>
          <Link to="/expedients">
            <ArrowLeft className="size-4" aria-hidden="true" />
            Volver al listado
          </Link>
        </Button>
        <EmptyState
          title="Expediente no disponible (HTTP 404 uniforme)"
          description={`El identificador "${expedientId}" no existe en los fixtures sintéticos de IMP-006 o queda fuera del alcance del actor (RN-003).`}
          action={
            <Button asChild>
              <Link to="/expedients">Ir a expedientes sintéticos</Link>
            </Button>
          }
        />
      </div>
    );
  }

  const documentColumns: DataTableColumn<DocumentListItem>[] = [
    {
      id: "docType",
      header: "Slot",
      cell: (doc) => (
        <Badge variant="outline" className="font-mono">
          {doc.docType}
        </Badge>
      ),
    },
    {
      id: "name",
      header: "Archivo (append-only RN-006)",
      cell: (doc) => (
        <div>
          <p className="font-medium text-ink">{doc.originalName}</p>
          <p className="font-mono text-[11px] text-ink-muted">
            v{doc.version} · {doc.mediaType} · {formatFileSize(doc.sizeBytes)}
            {doc.pages !== null ? ` · ${doc.pages} pág.` : " · imagen"}
          </p>
        </div>
      ),
    },
    {
      id: "uploadedAt",
      header: "Carga (Lima)",
      cell: (doc) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(doc.uploadedAt)}
        </span>
      ),
    },
    {
      id: "active",
      header: "Vigencia",
      cell: (doc) =>
        doc.active ? (
          <Badge variant="success">Activa</Badge>
        ) : (
          <Badge variant="secondary">Histórica</Badge>
        ),
    },
  ];

  const findingColumns: DataTableColumn<Finding>[] = [
    {
      id: "ruleId",
      header: "Regla",
      cell: (f) => (
        <span className="font-mono text-xs font-semibold text-brand-800">{f.ruleId}</span>
      ),
    },
    {
      id: "outcome",
      header: "Resultado",
      cell: (f) => (
        <Badge
          variant={
            f.outcome === "PASS" ? "success" : f.outcome === "FAIL" ? "destructive" : "warning"
          }
        >
          {f.outcome}
        </Badge>
      ),
    },
    {
      id: "severity",
      header: "Severidad",
      cell: (f) => <span className="font-mono text-xs">{f.severity}</span>,
    },
    {
      id: "message",
      header: "Evidencia determinista",
      cell: (f) => <span className="text-sm text-ink-secondary">{f.message}</span>,
    },
  ];

  const notificationColumns: DataTableColumn<NotificationListItem>[] = [
    {
      id: "workflow",
      header: "Workflow n8n",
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

  const activePdf = MOCK_DOCUMENTS_E02[0];

  return (
    <div className="space-y-6">
      <div>
        <Button variant="ghost" size="sm" asChild className="-ml-2 mb-2">
          <Link to="/expedients">
            <ArrowLeft className="size-4" aria-hidden="true" />
            Volver a expedientes
          </Link>
        </Button>

        <PageHeader
          eyebrow={`Expediente ${expedient.procedureCode} · ETag ${buildStrongEtag(expedient.version)}`}
          title={expedient.code}
          description="Estructura de detalle contractual (IMP-006). Agrupa documentos E02, visor React-PDF, extracciones E04, validaciones RN, historial y notificaciones E05 sin ejecutar lógica de decisión todavía."
          badge={<StatusBadge state={expedient.state} showCode />}
        />
      </div>

      <Tabs defaultValue="documents">
        <TabsList className="w-full justify-start overflow-x-auto">
          <TabsTrigger value="documents">
            <FileText className="size-3.5" aria-hidden="true" />
            Documentos (E02)
          </TabsTrigger>
          <TabsTrigger value="extractions">
            <CheckCircle2 className="size-3.5" aria-hidden="true" />
            Extracciones (E04)
          </TabsTrigger>
          <TabsTrigger value="validations">
            <ShieldAlert className="size-3.5" aria-hidden="true" />
            Validaciones RN
          </TabsTrigger>
          <TabsTrigger value="history">
            <Clock className="size-3.5" aria-hidden="true" />
            Historial
          </TabsTrigger>
          <TabsTrigger value="notifications">
            <Mail className="size-3.5" aria-hidden="true" />
            Notificaciones (E05)
          </TabsTrigger>
        </TabsList>

        <TabsContent value="documents" className="space-y-5">
          <div className="grid gap-6 xl:grid-cols-12">
            <div className="xl:col-span-7">
              <DataTable
                columns={documentColumns}
                data={MOCK_DOCUMENTS_E02}
                getRowKey={(doc) => doc.id}
                caption="Proyección sintética de GET /api/v1/expedients/{id}/documents (E02 · RF-005)."
              />
            </div>
            <div className="xl:col-span-5">
              <PdfPreviewFrame
                documentLabel={activePdf?.originalName ?? "documento-sintetico.pdf"}
                pageCountHint={activePdf?.pages ?? 2}
                sha256Preview={activePdf?.sha256}
              />
            </div>
          </div>
        </TabsContent>

        <TabsContent value="extractions" className="grid gap-4 lg:grid-cols-2">
          {MOCK_EXTRACTIONS_E04.map((ext) => (
            <Card key={ext.id}>
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="font-mono text-sm">{ext.documentType}</CardTitle>
                  <Badge variant="secondary" className="font-mono text-[11px]">
                    inputSeq={ext.inputSeq} · schema v{ext.schemaVersion}
                  </Badge>
                </div>
                <CardDescription>
                  Extracción sintética E04 con valores monetarios en cadena exacta (D06) y anclas de
                  evidencia por campo.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <dl className="grid grid-cols-2 gap-2 text-xs">
                  {Object.entries(ext.effective).map(([k, v]) => (
                    <div
                      key={k}
                      className="rounded border border-hairline-subtle bg-surface-subtle p-2"
                    >
                      <dt className="font-mono text-[11px] text-ink-muted">{k}</dt>
                      <dd className="mt-0.5 font-medium text-ink">
                        {k.toLowerCase().includes("amount")
                          ? formatPenDecimalString(typeof v === "string" ? v : null)
                          : String(v ?? "null (pendiente)")}
                      </dd>
                    </div>
                  ))}
                </dl>
              </CardContent>
            </Card>
          ))}
        </TabsContent>

        <TabsContent value="validations">
          <DataTable
            columns={findingColumns}
            data={MOCK_VALIDATION_SNAPSHOT.findings}
            getRowKey={(f) => `${f.ruleId}-${f.subjectKey}`}
            caption={`Snapshot sintético GET /api/v1/expedients/{id}/validations · status=${MOCK_VALIDATION_SNAPSHOT.status} · inputSeq=${MOCK_VALIDATION_SNAPSHOT.inputSeq}.`}
          />
        </TabsContent>

        <TabsContent value="history">
          <Card>
            <CardHeader>
              <CardTitle>Línea de tiempo contractual (UTC → America/Lima)</CardTitle>
              <CardDescription>
                Proyección sintética de GET /api/v1/expedients/{"{id}"}/history.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ol className="space-y-3 border-l-2 border-hairline pl-4">
                {MOCK_HISTORY.map((ev, index) => (
                  <li key={`${ev.eventType}-${index}`} className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-ink">
                        {ev.eventType}
                      </span>
                      <Badge variant="secondary" className="font-mono text-[10px]">
                        {ev.actorKind}
                      </Badge>
                      <span className="font-mono text-xs text-ink-muted tabular-nums">
                        {formatLimaDateTime(ev.at)}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-ink-secondary">
                      {ev.fromState ? <StatusBadge state={ev.fromState} /> : <span>∅</span>}
                      <span>→</span>
                      {ev.toState ? <StatusBadge state={ev.toState} /> : <span>—</span>}
                    </div>
                  </li>
                ))}
              </ol>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="notifications">
          <DataTable
            columns={notificationColumns}
            data={MOCK_NOTIFICATIONS_E05}
            getRowKey={(n) => n.id}
            caption="RN-019 / D16: el estado de envío por Resend (n8n) es independiente del estado administrativo del expediente."
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
