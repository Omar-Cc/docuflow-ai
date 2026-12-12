import * as React from "react";
import { Link } from "@tanstack/react-router";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Bot,
  CheckCircle2,
  Clock,
  FileText,
  History,
  Info,
  Loader2,
  RefreshCw,
  Save,
  Send,
  ShieldAlert,
} from "lucide-react";
import { isApiError } from "@/api/errors";
import {
  ConfirmActionDialog,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAuth } from "@/features/identity/auth-context";
import {
  AuthenticatedDocumentViewer,
  consumeCreatedDraftNotice,
  DocumentChecklist,
  DocumentUploadPanel,
  type DocumentUploadPanelHandle,
  DocumentVersionsSection,
  ExpedientHistorySection,
  generateClientIdempotencyKey,
  isEditableStateForApplicant,
  isValidUuid,
  mapIntakeApiError,
  useExpedientDetailQuery,
  useExpedientDocumentsQuery,
  useExpedientHistoryQuery,
  useProceduresQuery,
} from "@/features/intake";
import {
  ExpedientAutomationPanel,
  ExtractionReviewPanel,
  mapReviewApiError,
  ProcessingStatusPanel,
  ReviewDecisionPanel,
  useExpedientExtractionsQuery,
  useExpedientProcessingQuery,
  useExpedientValidationsQuery,
  useSubmitExpedientMutation,
  ValidationFindingsPanel,
} from "@/features/review";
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
  const role = actor?.role ?? "SOLICITANTE";
  const validUuid = isValidUuid(expedientId);

  const [createdNotice] = React.useState<{
    code: string;
    procedureCode: string;
  } | null>(() => (validUuid ? consumeCreatedDraftNotice(expedientId) : null));
  const [activeTab, setActiveTab] = React.useState<string>("documents");
  const [selectedDocType, setSelectedDocType] = React.useState<DocumentType | null>(null);
  const uploadPanelRef = React.useRef<DocumentUploadPanelHandle>(null);
  const [versionsSlotFilter, setVersionsSlotFilter] = React.useState<DocumentType | "ALL">("ALL");
  const [inspectedDocument, setInspectedDocument] = React.useState<DocumentListItem | null>(null);
  const [viewerTargetPage, setViewerTargetPage] = React.useState<number | undefined>(undefined);

  // Submission / Resubmission state
  const [submitDialogOpen, setSubmitDialogOpen] = React.useState(false);
  const [submitNotice, setSubmitNotice] = React.useState<string | null>(null);
  const [submitError, setSubmitError] = React.useState<string | null>(null);
  const pendingSubmitKeyRef = React.useRef<{ version: number; key: string } | null>(null);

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

  const isPostDraft = expedient !== null && expedient.state !== "BORRADOR";
  const canViewExtractions = role === "EVALUADOR" || role === "ADMINISTRADOR";
  const isEvaluationTabActive = activeTab === "evaluation";
  const shouldFetchReviewData =
    validUuid &&
    expedient !== null &&
    (isEvaluationTabActive ||
      expedient.state === "PRESENTADO" ||
      expedient.state === "EN_PROCESAMIENTO_IA" ||
      expedient.state === "EN_EVALUACION");

  const processingQuery = useExpedientProcessingQuery(expedientId, {
    revisionId: expedient?.revisionId ?? undefined,
    enabled: shouldFetchReviewData && isPostDraft,
    publicState: expedient?.state,
  });

  const extractionsQuery = useExpedientExtractionsQuery(
    expedientId,
    expedient?.revisionId ? { revisionId: expedient.revisionId, limit: 50 } : { limit: 50 },
    validUuid && expedient !== null && isPostDraft && isEvaluationTabActive && canViewExtractions,
  );

  const validationsQuery = useExpedientValidationsQuery(
    expedientId,
    validUuid && expedient !== null && isPostDraft && isEvaluationTabActive,
  );

  // Fetch recent history when OBSERVADO so applicant immediately sees observation reason
  const observationHistoryQuery = useExpedientHistoryQuery(
    expedientId,
    { limit: 10 },
    validUuid && expedient?.state === "OBSERVADO",
  );

  const submitMutation = useSubmitExpedientMutation(expedientId);

  // When polling detects a state/version transition, refresh expedient & analysis queries automatically
  const lastObservedProcessingKeyRef = React.useRef<string | null>(null);
  React.useEffect(() => {
    const pv = processingQuery.data?.data;
    if (!pv || !expedient) {
      return;
    }
    const key = `${pv.state}:${pv.status}:${pv.version}`;
    if (lastObservedProcessingKeyRef.current === null) {
      lastObservedProcessingKeyRef.current = key;
      return;
    }
    if (lastObservedProcessingKeyRef.current !== key) {
      lastObservedProcessingKeyRef.current = key;
      if (pv.state !== expedient.state || pv.version !== expedient.version) {
        void detailQuery.refetch();
      }
      if (pv.status === "SUCCEEDED" || pv.state === "EN_EVALUACION") {
        if (canViewExtractions) {
          void extractionsQuery.refetch();
        }
        void validationsQuery.refetch();
      }
    }
  }, [
    canViewExtractions,
    detailQuery,
    expedient,
    extractionsQuery,
    processingQuery.data,
    validationsQuery,
  ]);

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

  const activeDocuments = React.useMemo(
    () => activeDocsQuery.data?.items ?? [],
    [activeDocsQuery.data?.items],
  );

  const missingRequiredDocuments = React.useMemo(() => {
    const attached = new Set(activeDocuments.filter((d) => d.active).map((d) => d.docType));
    return requiredDocuments.filter((slot) => !attached.has(slot));
  }, [activeDocuments, requiredDocuments]);

  const latestObservationReason = React.useMemo(() => {
    const items = observationHistoryQuery.data?.items ?? [];
    const found = items.find(
      (ev) => ev.toState === "OBSERVADO" && ev.reason && ev.reason.trim().length > 0,
    );
    return found?.reason ?? null;
  }, [observationHistoryQuery.data?.items]);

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

  const versionDriftDetected =
    expedient !== null &&
    activeDocsQuery.data !== undefined &&
    activeDocsQuery.data.expedientVersion !== expedient.version;

  const handleReloadAll = React.useCallback(async () => {
    const tasks: Promise<unknown>[] = [detailQuery.refetch(), activeDocsQuery.refetch()];
    if (isPostDraft) {
      tasks.push(processingQuery.refetch());
      if (isEvaluationTabActive) {
        if (canViewExtractions) {
          tasks.push(extractionsQuery.refetch());
        }
        tasks.push(validationsQuery.refetch());
      }
    }
    await Promise.all(tasks);
  }, [
    activeDocsQuery,
    canViewExtractions,
    detailQuery,
    extractionsQuery,
    isEvaluationTabActive,
    isPostDraft,
    processingQuery,
    validationsQuery,
  ]);

  const handleUploadConfirmed = React.useCallback(
    (_uploaded: DocumentItem, _newEtag: string | null) => {
      void Promise.all([detailQuery.refetch(), activeDocsQuery.refetch()]);
    },
    [activeDocsQuery, detailQuery],
  );

  const handleInspectDocument = React.useCallback((doc: DocumentListItem) => {
    setViewerTargetPage(undefined);
    setInspectedDocument(doc);
  }, []);

  const handleInspectDocumentPage = React.useCallback((doc: DocumentListItem, page?: number) => {
    setInspectedDocument(doc);
    setViewerTargetPage(page);
  }, []);

  const handleInspectSlotVersions = React.useCallback((docType: DocumentType) => {
    setVersionsSlotFilter(docType);
    setActiveTab("versions");
  }, []);

  const handleConfirmSubmit = async () => {
    if (!expedient) {
      return;
    }
    setSubmitError(null);
    setSubmitNotice(null);

    const ifMatch = currentEtag ?? buildStrongEtag(expedient.version);
    const idempotencyKey =
      pendingSubmitKeyRef.current?.version === expedient.version
        ? pendingSubmitKeyRef.current.key
        : generateClientIdempotencyKey();
    pendingSubmitKeyRef.current = { version: expedient.version, key: idempotencyKey };

    try {
      const response = await submitMutation.mutateAsync({ ifMatch, idempotencyKey });
      pendingSubmitKeyRef.current = null;
      setSubmitNotice(
        `Expediente presentado correctamente (Revisión #${response.data.revisionNo} · Estado: Presentado · Versión v${response.data.version}). El procesamiento documental iniciará automáticamente.`,
      );
      setActiveTab("evaluation");
      void handleReloadAll();
    } catch (err) {
      const mapped = mapReviewApiError(err, "submit");
      if (!mapped.canSafeRetry) {
        pendingSubmitKeyRef.current = null;
      }
      setSubmitError(
        mapped.correlationId
          ? `${mapped.title}: ${mapped.message} (Ref: ${mapped.correlationId})`
          : `${mapped.title}: ${mapped.message}`,
      );
      if (mapped.requiresReload) {
        void handleReloadAll();
      }
    }
  };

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

  const canUpload = role === "SOLICITANTE" && isEditableStateForApplicant(expedient.state);
  const canSubmit = role === "SOLICITANTE" && isEditableStateForApplicant(expedient.state);
  const isResubmission = expedient.state === "OBSERVADO";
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
          }${expedient.rpaJob?.externalCode ? ` · Código externo: ${expedient.rpaJob.externalCode}` : ""}`}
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
              {canSubmit ? (
                <Button
                  type="button"
                  size="sm"
                  disabled={submitMutation.isPending}
                  onClick={() => {
                    setSubmitError(null);
                    setSubmitDialogOpen(true);
                  }}
                >
                  {submitMutation.isPending ? (
                    <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
                  ) : (
                    <Send className="size-3.5" aria-hidden="true" />
                  )}
                  {isResubmission ? "Subsanar y reenviar" : "Presentar expediente"}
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
            puedes adjuntar los documentos requeridos y luego presionar{" "}
            <strong>Presentar expediente</strong>.
          </AlertDescription>
        </Alert>
      ) : null}

      {submitNotice ? (
        <Alert variant="success" role="status">
          <CheckCircle2 className="size-4" aria-hidden="true" />
          <AlertTitle>Presentación registrada en el servidor</AlertTitle>
          <AlertDescription className="text-xs">{submitNotice}</AlertDescription>
        </Alert>
      ) : null}

      {submitError ? (
        <Alert variant="destructive" role="alert">
          <AlertCircle className="size-4" aria-hidden="true" />
          <AlertTitle>No se pudo presentar el expediente</AlertTitle>
          <AlertDescription className="text-xs">{submitError}</AlertDescription>
        </Alert>
      ) : null}

      {expedient.state === "OBSERVADO" ? (
        <Alert variant="warning" role="status">
          <AlertTriangle className="size-4" aria-hidden="true" />
          <AlertTitle>Expediente observado — subsanación requerida (RN-014)</AlertTitle>
          <AlertDescription className="text-xs space-y-1">
            {latestObservationReason ? (
              <p>
                <strong>Motivo de observación:</strong> {latestObservationReason}
              </p>
            ) : (
              <p>
                Revisa la pestaña <strong>Historial</strong> o{" "}
                <strong>Análisis y evaluación</strong> para consultar el detalle de las
                observaciones emitidas.
              </p>
            )}
            {role === "SOLICITANTE" ? (
              <p>
                Sustituye o adjunta las nuevas versiones de tus documentos (las versiones anteriores
                se conservan por RN-006) y luego haz clic en <strong>Subsanar y reenviar</strong>.
              </p>
            ) : null}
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
          <TabsTrigger value="evaluation">
            <ShieldAlert className="size-3.5" aria-hidden="true" />
            Análisis y evaluación
          </TabsTrigger>
          <TabsTrigger value="automation">
            <Bot className="size-3.5" aria-hidden="true" />
            RPA y notificaciones
          </TabsTrigger>
          <TabsTrigger value="history">
            <Clock className="size-3.5" aria-hidden="true" />
            Historial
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
                  onSelectSlotForUpload={(docType) =>
                    uploadPanelRef.current?.selectFileForSlot(docType)
                  }
                  onInspectDocument={handleInspectDocument}
                  onInspectSlotVersions={handleInspectSlotVersions}
                />

                {canUpload && effectiveUploadSlot ? (
                  <DocumentUploadPanel
                    ref={uploadPanelRef}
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
                      {role !== "SOLICITANTE"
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
                    targetPage={viewerTargetPage}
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
                  targetPage={viewerTargetPage}
                  onClose={inspectedDocument ? () => setInspectedDocument(null) : undefined}
                />
              </div>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="evaluation" className="space-y-6">
          {!isPostDraft ? (
            <Alert variant="info">
              <Info className="size-4" aria-hidden="true" />
              <AlertTitle>Expediente en borrador — pendiente de presentación</AlertTitle>
              <AlertDescription className="text-xs">
                Presenta el expediente para generar la primera revisión inmutable, ejecutar la
                clasificación/extracción IA y habilitar las validaciones deterministas.
              </AlertDescription>
            </Alert>
          ) : (
            <>
              <ProcessingStatusPanel
                expedient={expedient}
                currentEtag={currentEtag}
                role={role}
                processing={processingQuery.data?.data ?? null}
                isLoading={processingQuery.isLoading}
                isFetching={processingQuery.isFetching}
                error={processingQuery.error}
                onRefresh={() => void handleReloadAll()}
              />

              <div className="grid gap-6 xl:grid-cols-12">
                <div className="min-w-0 xl:col-span-7 space-y-6">
                  <ValidationFindingsPanel
                    snapshot={validationsQuery.data?.data ?? null}
                    isLoading={validationsQuery.isLoading}
                    isFetching={validationsQuery.isFetching}
                    error={validationsQuery.error}
                    onRefresh={() => void validationsQuery.refetch()}
                  />

                  {canViewExtractions ? (
                    <ExtractionReviewPanel
                      expedient={expedient}
                      currentEtag={currentEtag}
                      role={role}
                      requiredDocuments={requiredDocuments}
                      documents={activeDocuments}
                      extractions={extractionsQuery.data?.items ?? []}
                      isLoading={extractionsQuery.isLoading}
                      error={extractionsQuery.error}
                      onRefresh={() => void handleReloadAll()}
                      onInspectDocumentPage={handleInspectDocumentPage}
                    />
                  ) : (
                    <Alert variant="info">
                      <Info className="size-4" aria-hidden="true" />
                      <AlertTitle>Revisión detallada reservada al evaluador asignado</AlertTitle>
                      <AlertDescription className="text-xs">
                        Puedes seguir el estado del procesamiento IA y el resumen de validaciones de
                        tu expediente. Las extracciones detalladas y la decisión humana corresponden
                        al equipo evaluador.
                      </AlertDescription>
                    </Alert>
                  )}

                  <ReviewDecisionPanel
                    expedient={expedient}
                    currentEtag={currentEtag}
                    role={role}
                    validationSnapshot={validationsQuery.data?.data ?? null}
                    onRefresh={() => void handleReloadAll()}
                  />
                </div>

                <div className="min-w-0 xl:col-span-5">
                  <div className="xl:sticky xl:top-20 space-y-3">
                    {viewerTargetPage ? (
                      <div className="flex items-center justify-between rounded-md border border-brand-200 bg-brand-50 px-3 py-1.5 text-xs text-brand-900">
                        <span>Evidencia enfocada en página {viewerTargetPage}</span>
                        <Badge variant="default" className="font-mono text-[10px]">
                          Pág. {viewerTargetPage}
                        </Badge>
                      </div>
                    ) : null}
                    <AuthenticatedDocumentViewer
                      document={resolvedInspectedDocument}
                      targetPage={viewerTargetPage}
                      onClose={inspectedDocument ? () => setInspectedDocument(null) : undefined}
                    />
                  </div>
                </div>
              </div>
            </>
          )}
        </TabsContent>

        <TabsContent value="automation">
          <ExpedientAutomationPanel
            expedient={expedient}
            role={role}
            onRefreshExpedient={() => void handleReloadAll()}
          />
        </TabsContent>

        <TabsContent value="history">
          <ExpedientHistorySection expedientId={expedient.id} />
        </TabsContent>
      </Tabs>

      <ConfirmActionDialog
        open={submitDialogOpen}
        onOpenChange={setSubmitDialogOpen}
        title={isResubmission ? "Confirmar subsanación y reenvío" : "Confirmar presentación"}
        description={
          missingRequiredDocuments.length > 0
            ? `Faltan documentos obligatorios (${missingRequiredDocuments.join(", ")}). Conforme a RN-005, puedes presentar igualmente, pero los faltantes se registrarán como hallazgos bloqueantes en validación.`
            : isResubmission
              ? "Se creará una nueva revisión inmutable con las últimas versiones vigentes de tus documentos y se iniciará el procesamiento IA."
              : "Se creará la revisión inmutable del expediente y pasará a estado Presentado para procesamiento IA."
        }
        confirmLabel={isResubmission ? "Subsanar y reenviar" : "Presentar expediente"}
        metadataNote={`Expediente: ${expedient.code} · If-Match: ${currentEtag ?? buildStrongEtag(expedient.version)} · Adjuntos: ${activeDocuments.length}/${requiredDocuments.length}`}
        onConfirm={() => {
          void handleConfirmSubmit();
        }}
      />
    </div>
  );
}
