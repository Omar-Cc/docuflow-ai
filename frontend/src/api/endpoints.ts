import {
  actorSchema,
  assignmentQueuePageSchema,
  assignmentRequestSchema,
  assignmentResultSchema,
  auditPageSchema,
  correctionRequestSchema,
  correctionResultSchema,
  createExpedientRequestSchema,
  dashboardSummarySchema,
  documentItemSchema,
  documentPageSchema,
  expedientPageSchema,
  expedientSchema,
  extractionPageSchema,
  healthResponseSchema,
  historyPageSchema,
  loginRequestSchema,
  loginResultSchema,
  notificationPageSchema,
  proceduresSchema,
  processingResultSchema,
  processingViewSchema,
  reviewRequestSchema,
  reviewResultSchema,
  rpaJobPageSchema,
  rpaJobSchema,
  rpaRetryRequestSchema,
  submitResultSchema,
  userAdminViewSchema,
  userCreateRequestSchema,
  userPageSchema,
  userUpdateRequestSchema,
  validationSnapshotSchema,
} from "@/schemas/contracts";
import type {
  Actor,
  AssignmentQueuePage,
  AssignmentRequest,
  AssignmentResult,
  AuditPage,
  CorrectionRequest,
  CorrectionResult,
  CreateExpedientRequest,
  DashboardSummary,
  DocumentItem,
  DocumentPage,
  DocumentType,
  Expedient,
  ExpedientPage,
  ExtractionPage,
  HealthResponse,
  HistoryPage,
  HumanRole,
  LoginRequest,
  LoginResult,
  NotificationPage,
  NotificationStatus,
  NotificationWorkflow,
  Procedure,
  ProcedureCode,
  ProcessingResult,
  ProcessingView,
  PublicState,
  ResourceWithEtag,
  ReviewRequest,
  ReviewResult,
  RpaJob,
  RpaJobPage,
  RpaJobStatus,
  RpaRetryRequest,
  SubmitResult,
  UserAdminView,
  UserCreateRequest,
  UserPage,
  UserUpdateRequest,
  ValidationSnapshot,
} from "@/types/contracts";
import {
  DocuFlowHttpClient,
  type HttpClientConfig,
  type UnauthorizedListener,
} from "./http-client";

export interface CallOptions {
  signal?: AbortSignal;
  idempotencyKey?: string;
}

export interface VersionedCallOptions extends CallOptions {
  ifMatch: string;
}

export interface ListExpedientsParams {
  cursor?: string;
  limit?: number;
  procedureCode?: ProcedureCode;
  state?: PublicState;
  q?: string;
}

export interface ListDocumentsParams {
  cursor?: string;
  limit?: number;
  revisionId?: string;
  docType?: DocumentType;
  includeVersions?: boolean;
}

export interface ListExtractionsParams {
  cursor?: string;
  limit?: number;
  revisionId?: string;
  docType?: DocumentType;
}

export interface ListNotificationsParams {
  cursor?: string;
  limit?: number;
  workflow?: NotificationWorkflow;
  status?: NotificationStatus;
}

export interface ListRpaJobsParams {
  cursor?: string;
  limit?: number;
  status?: RpaJobStatus;
  expedientCode?: string;
}

export interface ListUsersParams {
  cursor?: string;
  limit?: number;
  role?: HumanRole;
  isActive?: boolean;
  q?: string;
}

export interface ListAuditParams {
  cursor?: string;
  limit?: number;
  correlationId?: string;
  action?: string;
  from?: string;
  to?: string;
}

/**
 * Strictly typed REST client covering the human and public operations
 * frozen in docs/contracts/openapi.yaml (v1.0.0).
 *
 * Explicitly excludes:
 * - E01 (PATCH /api/v1/expedients/{id}): deferred in v1.0.0.
 * - UiPath / n8n technical callbacks & /metrics: never invoked by browser clients.
 */
export function createDocuFlowApiClient(config?: HttpClientConfig) {
  const http = new DocuFlowHttpClient(config);

  return {
    baseUrl: http.configuredBaseUrl,

    subscribeUnauthorized(listener: UnauthorizedListener): () => void {
      return http.subscribeUnauthorized(listener);
    },

    setSessionSignalProvider(provider: (() => AbortSignal | undefined) | null): void {
      http.setSessionSignalProvider(provider);
    },

    // --- Health (outside /api/v1 per D13) ---
    getHealth(options?: CallOptions): Promise<ResourceWithEtag<HealthResponse>> {
      return http.request({
        method: "GET",
        path: "/health",
        requiresAuth: false,
        signal: options?.signal,
        responseSchema: healthResponseSchema,
      });
    },

    // --- Identidad (D03) ---
    login(payload: LoginRequest, options?: CallOptions): Promise<ResourceWithEtag<LoginResult>> {
      const valid = loginRequestSchema.parse(payload);
      return http.request({
        method: "POST",
        path: "/api/v1/auth/login",
        requiresAuth: false,
        body: valid,
        signal: options?.signal,
        responseSchema: loginResultSchema,
      });
    },

    getMe(options?: CallOptions): Promise<ResourceWithEtag<Actor>> {
      return http.request({
        method: "GET",
        path: "/api/v1/auth/me",
        signal: options?.signal,
        responseSchema: actorSchema,
      });
    },

    // --- Catálogo y Expedientes ---
    listProcedures(options?: CallOptions): Promise<ResourceWithEtag<Procedure[]>> {
      return http.request({
        method: "GET",
        path: "/api/v1/procedures",
        signal: options?.signal,
        responseSchema: proceduresSchema,
      });
    },

    listExpedients(
      params?: ListExpedientsParams,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<ExpedientPage>> {
      return http.request({
        method: "GET",
        path: "/api/v1/expedients",
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: expedientPageSchema,
      });
    },

    listUnassignedExpedients(
      params?: Omit<ListExpedientsParams, "state">,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<AssignmentQueuePage>> {
      return http.request({
        method: "GET",
        path: "/api/v1/expedients",
        query: { ...params, assignmentState: "UNASSIGNED" },
        signal: options?.signal,
        responseSchema: assignmentQueuePageSchema,
      });
    },

    createExpedient(
      payload: CreateExpedientRequest,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<Expedient>> {
      const valid = createExpedientRequestSchema.parse(payload);
      return http.request({
        method: "POST",
        path: "/api/v1/expedients",
        body: valid,
        idempotent: true,
        idempotencyKey: options?.idempotencyKey,
        signal: options?.signal,
        responseSchema: expedientSchema,
      });
    },

    getExpedient(id: string, options?: CallOptions): Promise<ResourceWithEtag<Expedient>> {
      return http.request({
        method: "GET",
        path: `/api/v1/expedients/${encodeURIComponent(id)}`,
        signal: options?.signal,
        responseSchema: expedientSchema,
      });
    },

    // --- Documentos y recuperación de borrador (E02 / RF-005) ---
    listExpedientDocuments(
      expedientId: string,
      params?: ListDocumentsParams,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<DocumentPage>> {
      return http.request({
        method: "GET",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/documents`,
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: documentPageSchema,
      });
    },

    uploadDocument(
      expedientId: string,
      payload: { docType: DocumentType; file: File | Blob; filename?: string },
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<DocumentItem>> {
      const formData = new FormData();
      formData.append("docType", payload.docType);
      if (payload.filename) {
        formData.append("file", payload.file, payload.filename);
      } else {
        formData.append("file", payload.file);
      }

      return http.request({
        method: "POST",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/documents`,
        formData,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: documentItemSchema,
      });
    },

    getDocumentContent(documentId: string, options?: CallOptions): Promise<ResourceWithEtag<Blob>> {
      return http.request<Blob>({
        method: "GET",
        path: `/api/v1/documents/${encodeURIComponent(documentId)}/content`,
        responseType: "blob",
        signal: options?.signal,
      });
    },

    // --- Presentación, Procesamiento IA (E03), Extracciones (E04) y Validaciones ---
    submitExpedient(
      expedientId: string,
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<SubmitResult>> {
      return http.request({
        method: "POST",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/submit`,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: submitResultSchema,
      });
    },

    requestProcessing(
      expedientId: string,
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<ProcessingResult>> {
      return http.request({
        method: "POST",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/process`,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: processingResultSchema,
      });
    },

    getExpedientProcessing(
      expedientId: string,
      params?: { revisionId?: string },
      options?: CallOptions,
    ): Promise<ResourceWithEtag<ProcessingView>> {
      return http.request({
        method: "GET",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/processing`,
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: processingViewSchema,
      });
    },

    listExpedientExtractions(
      expedientId: string,
      params?: ListExtractionsParams,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<ExtractionPage>> {
      return http.request({
        method: "GET",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/extractions`,
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: extractionPageSchema,
      });
    },

    getValidations(
      expedientId: string,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<ValidationSnapshot>> {
      return http.request({
        method: "GET",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/validations`,
        signal: options?.signal,
        responseSchema: validationSnapshotSchema,
      });
    },

    // --- Corrección, Decisión Humana e Historial ---
    correctExtraction(
      extractionId: string,
      payload: CorrectionRequest,
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<CorrectionResult>> {
      const valid = correctionRequestSchema.parse(payload);
      return http.request({
        method: "PATCH",
        path: `/api/v1/extractions/${encodeURIComponent(extractionId)}`,
        body: valid,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: correctionResultSchema,
      });
    },

    decideExpedient(
      expedientId: string,
      payload: ReviewRequest,
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<ReviewResult>> {
      const valid = reviewRequestSchema.parse(payload);
      return http.request({
        method: "POST",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/review`,
        body: valid,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: reviewResultSchema,
      });
    },

    getExpedientHistory(
      expedientId: string,
      params?: { cursor?: string; limit?: number },
      options?: CallOptions,
    ): Promise<ResourceWithEtag<HistoryPage>> {
      return http.request({
        method: "GET",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/history`,
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: historyPageSchema,
      });
    },

    // --- Notificaciones (E05) y RPA (E06 + retry) ---
    listExpedientNotifications(
      expedientId: string,
      params?: ListNotificationsParams,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<NotificationPage>> {
      return http.request({
        method: "GET",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/notifications`,
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: notificationPageSchema,
      });
    },

    listRpaJobs(
      params?: ListRpaJobsParams,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<RpaJobPage>> {
      return http.request({
        method: "GET",
        path: "/api/v1/rpa/jobs",
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: rpaJobPageSchema,
      });
    },

    retryRpaJob(
      jobId: string,
      payload: RpaRetryRequest,
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<RpaJob>> {
      const valid = rpaRetryRequestSchema.parse(payload);
      return http.request({
        method: "POST",
        path: `/api/v1/rpa/jobs/${encodeURIComponent(jobId)}/retry`,
        body: valid,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: rpaJobSchema,
      });
    },

    // --- Dashboard ---
    getDashboardSummary(
      params?: { procedureCode?: ProcedureCode },
      options?: CallOptions,
    ): Promise<ResourceWithEtag<DashboardSummary>> {
      return http.request({
        method: "GET",
        path: "/api/v1/dashboard/summary",
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: dashboardSummarySchema,
      });
    },

    // --- Administración: Usuarios (E07), Asignaciones (E08) y Auditoría (E09) ---
    listUsers(
      params?: ListUsersParams,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<UserPage>> {
      return http.request({
        method: "GET",
        path: "/api/v1/users",
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: userPageSchema,
      });
    },

    createUser(
      payload: UserCreateRequest,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<UserAdminView>> {
      const valid = userCreateRequestSchema.parse(payload);
      return http.request({
        method: "POST",
        path: "/api/v1/users",
        body: valid,
        idempotent: true,
        idempotencyKey: options?.idempotencyKey,
        signal: options?.signal,
        responseSchema: userAdminViewSchema,
      });
    },

    updateUser(
      userId: string,
      payload: UserUpdateRequest,
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<UserAdminView>> {
      const valid = userUpdateRequestSchema.parse(payload);
      return http.request({
        method: "PATCH",
        path: `/api/v1/users/${encodeURIComponent(userId)}`,
        body: valid,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: userAdminViewSchema,
      });
    },

    assignExpedient(
      expedientId: string,
      payload: AssignmentRequest,
      options: VersionedCallOptions,
    ): Promise<ResourceWithEtag<AssignmentResult>> {
      const valid = assignmentRequestSchema.parse(payload);
      return http.request({
        method: "PATCH",
        path: `/api/v1/expedients/${encodeURIComponent(expedientId)}/assignment`,
        body: valid,
        ifMatch: options.ifMatch,
        idempotent: true,
        idempotencyKey: options.idempotencyKey,
        signal: options.signal,
        responseSchema: assignmentResultSchema,
      });
    },

    listAudit(
      params?: ListAuditParams,
      options?: CallOptions,
    ): Promise<ResourceWithEtag<AuditPage>> {
      return http.request({
        method: "GET",
        path: "/api/v1/audit",
        query: params ? { ...params } : undefined,
        signal: options?.signal,
        responseSchema: auditPageSchema,
      });
    },
  };
}

export type DocuFlowApiClient = ReturnType<typeof createDocuFlowApiClient>;

export const docuFlowApi = createDocuFlowApiClient();
