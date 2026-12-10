import * as React from "react";
import { Link } from "@tanstack/react-router";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  FileText,
  History,
  Info,
  RefreshCw,
  Save,
  ShieldAlert,
} from "lucide-react";
import { isApiError } from "@/api/errors";
import { EmptyState, ErrorState, LoadingState, PageHeader, StatusBadge } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAuth } from "@/features/identity/auth-context";
import {
  AuthenticatedDocumentViewer,
  consumeCreatedDraftNotice,
  DocumentChecklist,
  DocumentUploadPanel,
  DocumentVersionsSection,
  ExpedientHistorySection,
  isEditableStateForApplicant,
  isValidUuid,
  mapIntakeApiError,
  useExpedientDetailQuery,
  useExpedientDocumentsQuery,
  useProceduresQuery,
} from "@/features/intake";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import type { DocumentItem, DocumentListItem, DocumentType } from "@/types/contracts";

export interface ExpedientDetailPageProps {
  expedientId: string;
}

const DEFAULT_SLOTS_BY_PROCEDURE: Record<"DF-01" | "DF-02", readonly DocumentType[]> = {
  "DF-01": ["DOC-R01", "DOC-R02", "DOC-R03"],
  "DF-02": ["DOC-C01", "DOC-C02"],
};

export function ExpedientDetailPage({ expedientId }: ExpedientDetailPageProps) {
  return <ExpedientDetailContent key={expedientId} expedientId={expedientId} />;
}

function ExpedientDetailContent({ expedientId }: ExpedientDetailPageProps) {
  const { actor } = useAuth();
  const validUuid = isValidUuid(expedientId);

  const [createdNotice] = React.useState<{
    code: string;
    procedureCode: string;
  } | null>(() => (validUuid ? consumeCreatedDraftNotice(expedientId) : null));
  const [activeTab, setActiveTab] = React.useState<string>("documents");
  const [selectedDocType, setSelectedDocType] = React.useState<DocumentType | null>(null);
  const [versionsSlotFilter, setVersionsSlotFilter] = React.useState<DocumentType | "ALL">("ALL");
  const [inspectedDocument, setInspectedDocument] = React.useState<DocumentListItem | null>(null);

  const detailQuery = useExpedientDetailQuery(expedientId, validUuid);
  const proceduresQuery = useProceduresQuery(validUuid);
  const activeDocsQuery = useExpedientDocumentsQuery(
    expedientId,
    { includeVersions: false, limit: 100 },
    validUuid && Boolean(detailQuery.data),
  );

  const expedient = detailQuery.data?.data ?? null;
  const currentEtag =
    detailQuery.data?.etag ?? (expedient ? buildStrongEtag(expedient.version) : null);

  const matchedProcedure = React.useMemo(() => {
    if (!expedient) {
      return null;
    }
    return proceduresQuery.data?.find((p) => p.code === expedient.procedureCode) ?? null;
  }, [expedient, proceduresQuery.data]);

  const requiredDocuments: readonly DocumentType[] = React.useMemo(() => {
    if (matchedProcedure && matchedProcedure.requiredDocuments.length > 0) {
      return matchedProcedure.requiredDocuments;
    }
    if (expedient) {
      return DEFAULT_SLOTS_BY_PROCEDURE[expedient.procedureCode];
    }
    return [];
  }, [expedient, matchedProcedure]);

  // Default selected upload slot to the first pending requirement (or first slot if all attached)
  const activeDocuments = React.useMemo(
    () => activeDocsQuery.data?.items ?? [],
    [activeDocsQuery.data?.items],
  );

  const effectiveUploadSlot: DocumentType | null = React.useMemo(() => {
    if (selectedDocType && requiredDocuments.includes(selectedDocType)) {
      return selectedDocType;
    }
    if (requiredDocuments.length === 0) {
      return null;
    }
    const attachedSet = new Set(activeDocuments.filter((d) => d.active).map((d) => d.docType));
    const firstPending = requiredDocuments.find((slot) => !attachedSet.has(slot));
    return firstPending ?? requiredDocuments[0] ?? null;
  }, [activeDocuments, requiredDocuments, selectedDocType]);

  const resolvedInspectedDocument = React.useMemo(() => {
    if (!inspectedDocument) {
      return null;
    }
    const stillActive = activeDocuments.some(
      (doc) => doc.id === inspectedDocument.id && doc.active,
    );
    if (stillActive === inspectedDocument.active) {
      return inspectedDocument;
    }
    return { ...inspectedDocument, active: stillActive };
  }, [activeDocuments, inspectedDocument]);

  // Detect version drift between detail and document list responses
  const versionDriftDetected =
    expedient !== null &&
    activeDocsQuery.data !== undefined &&
    activeDocsQuery.data.expedientVersion !== expedient.version;

  const handleReloadAll = React.useCallback(async () => {
    await Promise.all([detailQuery.refetch(), activeDocsQuery.refetch()]);
  }, [activeDocsQuery, detailQuery]);

  const handleUploadConfirmed = React.useCallback(
    (_uploaded: DocumentItem, _newEtag: string | null) => {
      void Promise.all([detailQuery.refetch(), activeDocsQuery.refetch()]);
    },
    [activeDocsQuery, detailQuery],
  );

  const handleInspectDocument = React.useCallback((doc: DocumentListItem) => {
    setInspectedDocument(doc);
  }, []);

  const handleInspectSlotVersions = React.useCallback((docType: DocumentType) => {
    setVersionsSlotFilter(docType);
    setActiveTab("versions");
  }, []);

  const handleSelectSlotForUpload = React.useCallback((docType: DocumentType) => {
    setSelectedDocType(docType);
    setActiveTab("documents");
  }, []);

  // Resolve IMP-007.2 / IMP-007.3 observation: non-UUID path params (e.g. public code)
  // must show a clean uniform unavailable view rather than sending malformed IDs.
  if (!validUuid) {
    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" asChild className="-ml-2">
          <Link to="/expedients">
            <ArrowLeft className="size-4" aria-hidden="true" />
            Volver al listado de expedientes
          </Link>
        </Button>
        <EmptyState
          title="Expediente no disponible"
          description="El identificador indicado en la dirección no corresponde a un expediente válido. Abre el expediente desde el listado para navegar mediante su identificador interno único."
          action={
            <Button asChild>
              <Link to="/expedients">Ir a expedientes</Link>
            </Button>
          }
        />
      </div>
    );
  }

  if (detailQuery.isLoading) {
    return <LoadingState label="Recuperando información del expediente..." />;
  }

  if (detailQuery.isError || !expedient) {
    const err = detailQuery.error;
    const isUniformNotFound = isApiError(err) && err.isNotFound;
    const mapped = mapIntakeApiError(err, "detail");

    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" asChild className="-ml-2">
          <Link to="/expedients">
            <ArrowLeft className="size-4" aria-hidden="true" />
            Volver al listado de expedientes
          </Link>
        </Button>

        {isUniformNotFound ? (
          <EmptyState
            title="Expediente no disponible"
            description="El expediente solicitado no existe o no forma parte del alcance autorizado para tu cuenta."
            action={
              <Button asChild>
                <Link to="/expedients">Volver a mis expedientes</Link>
              </Button>
            }
          />
        ) : (
          <ErrorState
            title={mapped.title}
            message={mapped.message}
            error={err}
            onRetry={() => void detailQuery.refetch()}
          />
        )}
      </div>
    );
  }

  const canUpload = actor?.role === "SOLICITANTE" && isEditableStateForApplicant(expedient.state);
  const procedureName =
    matchedProcedure?.name ??
    (expedient.procedureCode === "DF-01" ? "Reembolso de gastos" : "Solicitud de adquisición");
  const hasExistingDocInSelectedSlot =
    effectiveUploadSlot !== null &&
    activeDocuments.some((doc) => doc.active && doc.docType === effectiveUploadSlot);

  return (
    <div className="space-y-6">
      <div>
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <Button variant="ghost" size="sm" asChild className="-ml-2">
            <Link to="/expedients">
              <ArrowLeft className="size-4" aria-hidden="true" />
              Volver a expedientes
            </Link>
          </Button>
        </div>

        <PageHeader
          eyebrow={`${expedient.procedureCode} — ${procedureName}`}
          title={expedient.code}
          description={`Última actualización: ${formatLimaDateTime(expedient.updatedAt)} · Versión actual: v${expedient.version} · ${
            expedient.assigneeId ? "Evaluador asignado" : "Sin evaluador asignado"
          }`}
          badge={<StatusBadge state={expedient.state} />}
          actions={
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={detailQuery.isFetching || activeDocsQuery.isFetching}
                onClick={() => void handleReloadAll()}
              >
                <RefreshCw
                  className={`size-3.5 ${detailQuery.isFetching || activeDocsQuery.isFetching ? "animate-spin" : ""}`}
                  aria-hidden="true"
                />
                Sincronizar
              </Button>
              {canUpload ? (
                <Button variant="secondary" size="sm" asChild>
                  <Link to="/expedients">
                    <Save className="size-3.5" aria-hidden="true" />
                    Guardar borrador y volver
                  </Link>
                </Button>
              ) : null}
            </div>
          }
        />
      </div>

      {createdNotice ? (
        <Alert variant="success" role="status">
          <CheckCircle2 className="size-4" aria-hidden="true" />
          <AlertTitle>Borrador creado correctamente: {createdNotice.code}</AlertTitle>
          <AlertDescription className="text-xs">
            El expediente fue registrado en el servidor en estado <strong>Borrador</strong>. Ahora
            puedes adjuntar los documentos requeridos o salir y retomar tu avance más adelante desde{" "}
            <strong>Mis expedientes</strong>.
          </AlertDescription>
        </Alert>
      ) : null}

      {versionDriftDetected ? (
        <Alert variant="warning" role="alert">
          <AlertTriangle className="size-4" aria-hidden="true" />
          <AlertTitle>El expediente cambió en el servidor</AlertTitle>
          <AlertDescription className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span>
              La cabecera del expediente muestra v{expedient.version} mientras que la lista de
              documentos refleja v{activeDocsQuery.data?.expedientVersion}. Sincroniza antes de
              cargar nuevos archivos.
            </span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => void handleReloadAll()}
            >
              <RefreshCw className="size-3.5" aria-hidden="true" />
              Sincronizar ahora
            </Button>
          </AlertDescription>
        </Alert>
      ) : null}

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="w-full justify-start overflow-x-auto">
          <TabsTrigger value="documents">
            <FileText className="size-3.5" aria-hidden="true" />
            Documentos y checklist
          </TabsTrigger>
          <TabsTrigger value="versions">
            <History className="size-3.5" aria-hidden="true" />
            Versiones documentales
          </TabsTrigger>
          <TabsTrigger value="history">
            <Clock className="size-3.5" aria-hidden="true" />
            Historial
          </TabsTrigger>
          <TabsTrigger value="evaluation">
            <ShieldAlert className="size-3.5" aria-hidden="true" />
            Análisis y evaluación
          </TabsTrigger>
        </TabsList>

        <TabsContent value="documents" className="space-y-6">
          {activeDocsQuery.isLoading ? (
            <LoadingState label="Recuperando documentos adjuntos del expediente..." />
          ) : activeDocsQuery.isError ? (
            <ErrorState
              error={activeDocsQuery.error}
              message={mapIntakeApiError(activeDocsQuery.error, "detail").message}
              onRetry={() => void activeDocsQuery.refetch()}
            />
          ) : (
            <div className="grid gap-6 xl:grid-cols-12">
              <div className="min-w-0 xl:col-span-7 space-y-6">
                <DocumentChecklist
                  requiredDocuments={requiredDocuments}
                  activeDocuments={activeDocuments}
                  canUpload={canUpload}
                  selectedDocumentId={inspectedDocument?.id ?? null}
                  activeUploadSlot={canUpload ? effectiveUploadSlot : null}
                  onSelectSlotForUpload={handleSelectSlotForUpload}
                  onInspectDocument={handleInspectDocument}
                  onInspectSlotVersions={handleInspectSlotVersions}
                />

                {canUpload && effectiveUploadSlot ? (
                  <DocumentUploadPanel
                    expedientId={expedient.id}
                    requiredDocuments={requiredDocuments}
                    currentEtag={currentEtag}
                    currentVersion={expedient.version}
                    selectedDocType={effectiveUploadSlot}
                    onDocTypeChange={setSelectedDocType}
                    hasExistingDocumentInSlot={hasExistingDocInSelectedSlot}
                    onReloadExpedient={handleReloadAll}
                    onUploadConfirmed={handleUploadConfirmed}
                  />
                ) : (
                  <Alert variant="info">
                    <Info className="size-4" aria-hidden="true" />
                    <AlertTitle>Carga de documentos en modo solo lectura</AlertTitle>
                    <AlertDescription className="text-xs">
                      {actor?.role !== "SOLICITANTE"
                        ? "Tu perfil puede consultar los documentos autorizados, pero solo el solicitante propietario puede adjuntar o sustituir archivos."
                        : "Este expediente no admite carga ni sustitución de documentos en su estado actual."}
                    </AlertDescription>
                  </Alert>
                )}
              </div>

              <div className="min-w-0 xl:col-span-5">
                <div className="xl:sticky xl:top-20">
                  <AuthenticatedDocumentViewer
                    document={resolvedInspectedDocument}
                    onClose={inspectedDocument ? () => setInspectedDocument(null) : undefined}
                  />
                </div>
              </div>
            </div>
          )}
        </TabsContent>

        <TabsContent value="versions" className="space-y-6">
          <div className="grid gap-6 xl:grid-cols-12">
            <div className="min-w-0 xl:col-span-7">
              <DocumentVersionsSection
                expedientId={expedient.id}
                requiredDocuments={requiredDocuments}
                initialSlotFilter={versionsSlotFilter}
                onSlotFilterChange={setVersionsSlotFilter}
                selectedDocumentId={inspectedDocument?.id ?? null}
                onInspectDocument={handleInspectDocument}
              />
            </div>
            <div className="min-w-0 xl:col-span-5">
              <div className="xl:sticky xl:top-20">
                <AuthenticatedDocumentViewer
                  document={resolvedInspectedDocument}
                  onClose={inspectedDocument ? () => setInspectedDocument(null) : undefined}
                />
              </div>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="history">
          <ExpedientHistorySection expedientId={expedient.id} />
        </TabsContent>

        <TabsContent value="evaluation">
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="text-base">
                  Presentación, extracción inteligente y evaluación
                </CardTitle>
                <Badge variant="mock">Próximamente</Badge>
              </div>
              <CardDescription>
                Esta etapa se habilitará en las siguientes entregas de la plataforma.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-sm text-ink-secondary">
              <p>
                Tu borrador y los documentos adjuntos ya se encuentran almacenados de forma segura
                en el servidor. Actualmente no se ejecutan procesos de extracción automática,
                validación de reglas de negocio, decisiones de evaluación ni notificaciones.
              </p>
              <div className="rounded-md border border-hairline-subtle bg-surface-subtle p-4 text-xs space-y-1.5">
                <p className="font-semibold text-ink">Capacidades pendientes de habilitación:</p>
                <ul className="list-disc pl-5 space-y-1">
                  <li>Presentación formal del borrador para procesamiento documental.</li>
                  <li>Extracción asistida de campos y validación automática de reglas.</li>
                  <li>Revisión humana, observaciones, aprobación y registro automatizado.</li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
