/**
 * DocuFlow AI — Frozen Contract Types (OpenAPI v1.0.0)
 * Source of truth: docs/contracts/openapi.yaml (SHA-256 verified in manifest-v1.0.0.json).
 *
 * - Strictly 11 public states (docs/domain/state-machine.md).
 * - Strictly 3 human roles (docs/domain/authorization-matrix.md).
 * - E01 (PATCH /api/v1/expedients/{id}) is deferred and intentionally excluded.
 * - E02 (GET /api/v1/expedients/{id}/documents) is active for RF-005.
 */

export const PUBLIC_STATES = [
  "BORRADOR",
  "PRESENTADO",
  "EN_PROCESAMIENTO_IA",
  "EN_EVALUACION",
  "OBSERVADO",
  "APROBADO",
  "RECHAZADO",
  "PENDIENTE_REGISTRO",
  "REGISTRO_EN_PROCESO",
  "ERROR_RPA",
  "REGISTRADO",
] as const;

export type PublicState = (typeof PUBLIC_STATES)[number];

export const PUBLIC_STATE_LABELS: Record<PublicState, string> = {
  BORRADOR: "Borrador",
  PRESENTADO: "Presentado",
  EN_PROCESAMIENTO_IA: "En procesamiento IA",
  EN_EVALUACION: "En evaluación",
  OBSERVADO: "Observado",
  APROBADO: "Aprobado",
  RECHAZADO: "Rechazado",
  PENDIENTE_REGISTRO: "Pendiente de registro",
  REGISTRO_EN_PROCESO: "Registro en proceso",
  ERROR_RPA: "Error RPA",
  REGISTRADO: "Registrado",
};

export const PROCEDURE_CODES = ["DF-01", "DF-02"] as const;
export type ProcedureCode = (typeof PROCEDURE_CODES)[number];

export const DOCUMENT_TYPES = ["DOC-R01", "DOC-R02", "DOC-R03", "DOC-C01", "DOC-C02"] as const;
export type DocumentType = (typeof DOCUMENT_TYPES)[number];

export const DOCUMENT_MEDIA_TYPES = ["application/pdf", "image/jpeg", "image/png"] as const;
export type DocumentMediaType = (typeof DOCUMENT_MEDIA_TYPES)[number];

export const HUMAN_ROLES = ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"] as const;
export type HumanRole = (typeof HUMAN_ROLES)[number];

export const HUMAN_ROLE_LABELS: Record<HumanRole, string> = {
  SOLICITANTE: "Solicitante",
  EVALUADOR: "Evaluador",
  ADMINISTRADOR: "Administrador",
};

export type ProcessingStatus = "QUEUED" | "RUNNING" | "SUCCEEDED" | "FAILED";
export type FindingOutcome = "PASS" | "FAIL" | "PENDING" | "NOT_APPLICABLE";
export type FindingSeverity = "BLOCK" | "WARN" | "INFO" | "ERR" | "PEND";
export type ReviewDecision = "APPROVE" | "OBSERVE" | "REJECT";
export type RpaJobStatus = "PENDING" | "RUNNING" | "SUCCEEDED" | "FAILED" | "UNCERTAIN";
export type RpaAttemptMode = "REGISTER" | "RECONCILE";
export type NotificationWorkflow = "WF-01" | "WF-02" | "WF-03";
export type NotificationStatus = "PENDING" | "DISPATCHING" | "ACCEPTED" | "FAILED" | "UNCERTAIN";
export type DashboardScope = "GLOBAL" | "ASSIGNED";
export type HistoryActorKind = "HUMAN" | "TECHNICAL" | "SYSTEM";
export type AuditActorKind = "HUMAN" | "TECHNICAL" | "INTERNAL";

export interface ErrorField {
  field: string;
  code: string;
}

export interface ApiErrorPayload {
  code: string;
  message: string;
  correlationId: string;
  fields?: ErrorField[];
}

export interface Actor {
  id: string;
  displayName: string;
  role: HumanRole;
}

export interface LoginRequest {
  login: string;
  password: string;
}

export interface LoginResult {
  accessToken: string;
  tokenType: "Bearer";
  expiresInSeconds: 900;
  actor: Actor;
}

export interface Procedure {
  code: ProcedureCode;
  name: string;
  requiredDocuments: DocumentType[];
}

export interface CreateExpedientRequest {
  procedureCode: ProcedureCode;
}

export interface RpaJob {
  id: string;
  status: RpaJobStatus;
  version: number;
  externalCode: string | null;
}

export interface Expedient {
  id: string;
  code: string;
  procedureCode: ProcedureCode;
  state: PublicState;
  version: number;
  revisionId: string | null;
  assigneeId: string | null;
  updatedAt: string;
  rpaJob?: RpaJob;
}

export interface ExpedientPage {
  items: Expedient[];
  nextCursor: string | null;
}

export interface AssignmentQueueItem {
  id: string;
  code: string;
  procedureCode: ProcedureCode;
  state: PublicState;
  version: number;
  updatedAt: string;
}

export interface AssignmentQueuePage {
  items: AssignmentQueueItem[];
  nextCursor: string | null;
}

export interface DocumentItem {
  id: string;
  docType: DocumentType;
  version: number;
  mediaType: DocumentMediaType;
  sizeBytes: number;
  sha256: string;
  pages: number | null;
  expedientVersion: number;
}

export interface DocumentListItem {
  id: string;
  docType: DocumentType;
  version: number;
  mediaType: DocumentMediaType;
  sizeBytes: number;
  sha256: string;
  pages: number | null;
  originalName: string;
  uploadedAt: string;
  active: boolean;
}

export interface DocumentPage {
  items: DocumentListItem[];
  nextCursor: string | null;
  expedientVersion: number;
}

export interface SubmitResult {
  expedientId: string;
  revisionId: string;
  revisionNo: number;
  processingJobId: string;
  state: "PRESENTADO";
  version: number;
}

export interface ProcessingResult {
  jobId: string;
  revisionId: string;
  status: ProcessingStatus;
  state: PublicState;
  version: number;
}

export interface ProcessingView {
  revisionId: string | null;
  jobId: string | null;
  status: ProcessingStatus | null;
  state: PublicState;
  version: number;
  recoverable: boolean;
  updatedAt: string;
}

export interface Finding {
  ruleId: string;
  subjectKey: string;
  outcome: FindingOutcome;
  severity: FindingSeverity;
  message: string;
}

export interface ValidationSnapshot {
  revisionId: string | null;
  runId: string | null;
  inputSeq: number;
  status: "READY" | "NOT_READY";
  findings: Finding[];
  version: number;
}

export type CorrectionValue =
  string | number | boolean | null | Record<string, unknown> | unknown[];

export interface Correction {
  field: string;
  value: CorrectionValue;
}

export interface CorrectionRequest {
  revisionId: string;
  changes: Correction[];
  reason: string;
}

export interface CorrectionResult {
  extractionId: string;
  revisionId: string;
  inputSeq: number;
  version: number;
}

export interface DuplicateReview {
  ruleId: "RN-R06";
  note: string;
}

export interface ReviewRequest {
  revisionId: string;
  inputSeq: number;
  decision: ReviewDecision;
  reason?: string;
  duplicateReview?: DuplicateReview;
}

export interface ReviewResult {
  reviewId: string;
  expedientId: string;
  revisionId: string;
  state: "OBSERVADO" | "RECHAZADO" | "PENDIENTE_REGISTRO";
  version: number;
  rpaJobId: string | null;
}

export interface HistoryItem {
  at: string;
  actorKind: HistoryActorKind;
  eventType: string;
  fromState: PublicState | null;
  toState: PublicState | null;
  revisionId: string | null;
  reason?: string;
}

export interface HistoryPage {
  items: HistoryItem[];
  nextCursor: string | null;
}

export interface FieldEvidenceAnchor {
  page: number;
  excerpt: string | null;
}

export type FieldEvidenceMap = Record<string, FieldEvidenceAnchor[]>;

export interface Docr01Data {
  requester: string | null;
  reason: string | null;
  requestDate: string | null;
  requestedAmount: string | null;
  currency: string | null;
}

export interface Docr02Data {
  issuerName: string | null;
  issuerRuc: string | null;
  issueDate: string | null;
  receiptType: string | null;
  series: string | null;
  number: string | null;
  currency: string | null;
  totalAmount: string | null;
}

export interface Docr03Data {
  paymentDate: string | null;
  paidAmount: string | null;
  operationReference: string | null;
  currency: string | null;
}

export interface Docc01LineItem {
  sku: string | null;
  name: string | null;
  unit: string | null;
  quantity: string | null;
}

export interface Docc01Data {
  department: string | null;
  requester: string | null;
  justification: string | null;
  budgetAmount: string | null;
  currency: string | null;
  items: Docc01LineItem[] | null;
}

export interface Docc02LineItem {
  sku: string | null;
  name: string | null;
  unit: string | null;
  quantity: string | null;
  unitPrice: string | null;
  lineSubtotal: string | null;
  lineTotal: string | null;
  discountAmount: string | null;
  taxAmount: string | null;
  priceBasis: "FINAL" | "BEFORE_ADJUSTMENTS" | null;
}

export interface Docc02Data {
  supplier: string | null;
  supplierRuc: string | null;
  issueDate: string | null;
  validFrom: string | null;
  validUntil: string | null;
  currency: string | null;
  items: Docc02LineItem[] | null;
  subtotal: string | null;
  discountAmount: string | null;
  taxAmount: string | null;
  totalAmount: string | null;
}

export interface ExtractionBase<TType extends DocumentType, TData> {
  id: string;
  revisionId: string;
  documentId: string;
  documentType: TType;
  inputSeq: number;
  schemaVersion: 1;
  original: TData;
  effective: TData;
  fieldEvidence: FieldEvidenceMap;
}

export type ExtractionView =
  | ExtractionBase<"DOC-R01", Docr01Data>
  | ExtractionBase<"DOC-R02", Docr02Data>
  | ExtractionBase<"DOC-R03", Docr03Data>
  | ExtractionBase<"DOC-C01", Docc01Data>
  | ExtractionBase<"DOC-C02", Docc02Data>;

export interface ExtractionPage {
  items: ExtractionView[];
  nextCursor: string | null;
}

export interface NotificationListItem {
  id: string;
  workflow: NotificationWorkflow;
  status: NotificationStatus;
  createdAt: string;
  updatedAt: string;
}

export interface NotificationPage {
  items: NotificationListItem[];
  nextCursor: string | null;
}

export interface RpaJobListItem {
  id: string;
  expedientCode: string;
  status: RpaJobStatus;
  version: number;
  updatedAt: string;
  attemptId: string | null;
  attemptNo: number | null;
  mode: RpaAttemptMode | null;
}

export interface RpaJobPage {
  items: RpaJobListItem[];
  nextCursor: string | null;
}

export interface RpaRetryRequest {
  reason: string;
}

export interface DashboardSummary {
  total: number;
  registered: number;
  observed: number;
  pending: number;
  scope: DashboardScope;
}

export interface UserAdminView {
  id: string;
  login: string;
  displayName: string;
  email: string | null;
  role: HumanRole;
  isActive: boolean;
  version: number;
  createdAt: string;
}

export interface UserCreateRequest {
  login: string;
  displayName: string;
  email?: string | null;
  role: HumanRole;
  initialPassword: string;
}

export interface UserUpdateRequest {
  displayName?: string;
  email?: string | null;
  role?: HumanRole;
  isActive?: boolean;
}

export interface UserPage {
  items: UserAdminView[];
  nextCursor: string | null;
}

export interface AssignmentRequest {
  assigneeId: string;
  reason: string;
}

export interface AssignmentResult {
  id: string;
  assigneeId: string;
  version: number;
  updatedAt: string;
}

export interface AuditItem {
  id: string;
  action: string;
  actorKind: AuditActorKind;
  actorUserId: string | null;
  subjectId: string | null;
  expedientId: string | null;
  outcome: string;
  correlationId: string;
  occurredAt: string;
}

export interface AuditPage {
  items: AuditItem[];
  nextCursor: string | null;
}

export interface HealthResponse {
  status: "ok";
}

/** Envelope returned by typed client operations when strong ETag metadata is relevant. */
export interface ResourceWithEtag<T> {
  data: T;
  etag: string | null;
}
