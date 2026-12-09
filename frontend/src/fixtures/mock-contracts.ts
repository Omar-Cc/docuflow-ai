import type {
  Actor,
  AssignmentQueueItem,
  AuditItem,
  DashboardSummary,
  DocumentListItem,
  Expedient,
  ExtractionView,
  HistoryItem,
  HumanRole,
  NotificationListItem,
  Procedure,
  RpaJobListItem,
  UserAdminView,
  ValidationSnapshot,
} from "@/types/contracts";

/**
 * MOCK / DESARROLLO — Synthetic contract-compliant fixtures (OpenAPI v1.0.0).
 * Zero real PII. Never represents live FastAPI, Gemini, Resend, or UiPath data.
 */

export const MOCK_ACTORS: Record<HumanRole, Actor> = {
  SOLICITANTE: {
    id: "00000000-0000-4000-8000-000000000008",
    displayName: "Solicitante Sintético",
    role: "SOLICITANTE",
  },
  EVALUADOR: {
    id: "00000000-0000-4000-8000-000000000009",
    displayName: "Evaluador Sintético",
    role: "EVALUADOR",
  },
  ADMINISTRADOR: {
    id: "00000000-0000-4000-8000-000000000010",
    displayName: "Administrador Sintético",
    role: "ADMINISTRADOR",
  },
};

export const MOCK_PROCEDURES: Procedure[] = [
  {
    code: "DF-01",
    name: "Reembolso",
    requiredDocuments: ["DOC-R01", "DOC-R02", "DOC-R03"],
  },
  {
    code: "DF-02",
    name: "Adquisición",
    requiredDocuments: ["DOC-C01", "DOC-C02"],
  },
];

export const MOCK_EXPEDIENTS: Expedient[] = [
  {
    id: "00000000-0000-4000-8000-000000000101",
    code: "EXP-SINT-0001",
    procedureCode: "DF-01",
    state: "BORRADOR",
    version: 1,
    revisionId: null,
    assigneeId: null,
    updatedAt: "2026-12-09T17:00:00Z",
  },
  {
    id: "00000000-0000-4000-8000-000000000102",
    code: "EXP-SINT-0002",
    procedureCode: "DF-01",
    state: "EN_EVALUACION",
    version: 4,
    revisionId: "00000000-0000-4000-8000-000000000202",
    assigneeId: MOCK_ACTORS.EVALUADOR.id,
    updatedAt: "2026-12-09T18:15:00Z",
  },
  {
    id: "00000000-0000-4000-8000-000000000103",
    code: "EXP-SINT-0003",
    procedureCode: "DF-02",
    state: "OBSERVADO",
    version: 5,
    revisionId: "00000000-0000-4000-8000-000000000203",
    assigneeId: MOCK_ACTORS.EVALUADOR.id,
    updatedAt: "2026-12-09T18:40:00Z",
  },
  {
    id: "00000000-0000-4000-8000-000000000104",
    code: "EXP-SINT-0004",
    procedureCode: "DF-02",
    state: "EN_PROCESAMIENTO_IA",
    version: 2,
    revisionId: "00000000-0000-4000-8000-000000000204",
    assigneeId: MOCK_ACTORS.EVALUADOR.id,
    updatedAt: "2026-12-09T19:02:00Z",
  },
  {
    id: "00000000-0000-4000-8000-000000000105",
    code: "EXP-SINT-0005",
    procedureCode: "DF-01",
    state: "ERROR_RPA",
    version: 7,
    revisionId: "00000000-0000-4000-8000-000000000205",
    assigneeId: MOCK_ACTORS.ADMINISTRADOR.id,
    updatedAt: "2026-12-09T19:30:00Z",
    rpaJob: {
      id: "00000000-0000-4000-8000-000000000305",
      status: "UNCERTAIN",
      version: 2,
      externalCode: null,
    },
  },
  {
    id: "00000000-0000-4000-8000-000000000106",
    code: "EXP-SINT-0006",
    procedureCode: "DF-01",
    state: "REGISTRADO",
    version: 8,
    revisionId: "00000000-0000-4000-8000-000000000206",
    assigneeId: MOCK_ACTORS.EVALUADOR.id,
    updatedAt: "2026-12-09T20:10:00Z",
    rpaJob: {
      id: "00000000-0000-4000-8000-000000000306",
      status: "SUCCEEDED",
      version: 3,
      externalCode: "LEG-SINT-2026-0042",
    },
  },
];

export const MOCK_DOCUMENTS_E02: DocumentListItem[] = [
  {
    id: "00000000-0000-4000-8000-000000000401",
    docType: "DOC-R01",
    version: 1,
    mediaType: "application/pdf",
    sizeBytes: 245_800,
    sha256: "a".repeat(64),
    pages: 2,
    originalName: "solicitud-reembolso-sintetica.pdf",
    uploadedAt: "2026-12-09T17:12:00Z",
    active: true,
  },
  {
    id: "00000000-0000-4000-8000-000000000402",
    docType: "DOC-R02",
    version: 2,
    mediaType: "application/pdf",
    sizeBytes: 512_140,
    sha256: "b".repeat(64),
    pages: 1,
    originalName: "comprobante-e001-sintetico-v2.pdf",
    uploadedAt: "2026-12-09T17:18:00Z",
    active: true,
  },
  {
    id: "00000000-0000-4000-8000-000000000403",
    docType: "DOC-R03",
    version: 1,
    mediaType: "image/png",
    sizeBytes: 189_320,
    sha256: "c".repeat(64),
    pages: null,
    originalName: "constancia-pago-sintetica.png",
    uploadedAt: "2026-12-09T17:20:00Z",
    active: true,
  },
];

export const MOCK_EXTRACTIONS_E04: ExtractionView[] = [
  {
    id: "00000000-0000-4000-8000-000000000501",
    revisionId: "00000000-0000-4000-8000-000000000202",
    documentId: "00000000-0000-4000-8000-000000000401",
    documentType: "DOC-R01",
    inputSeq: 1,
    schemaVersion: 1,
    original: {
      requester: "Solicitante Sintético",
      reason: "Movilidad académica local sintética",
      requestDate: "2026-12-08",
      requestedAmount: "350.00",
      currency: "PEN",
    },
    effective: {
      requester: "Solicitante Sintético",
      reason: "Movilidad académica local sintética",
      requestDate: "2026-12-08",
      requestedAmount: "350.00",
      currency: "PEN",
    },
    fieldEvidence: {
      "/requestedAmount": [{ page: 1, excerpt: "Monto solicitado: S/ 350.00" }],
      "/requestDate": [{ page: 1, excerpt: "Fecha de solicitud: 2026-12-08" }],
    },
  },
  {
    id: "00000000-0000-4000-8000-000000000502",
    revisionId: "00000000-0000-4000-8000-000000000202",
    documentId: "00000000-0000-4000-8000-000000000402",
    documentType: "DOC-R02",
    inputSeq: 1,
    schemaVersion: 1,
    original: {
      issuerName: "Proveedor Comercial Sintético S.A.C.",
      issuerRuc: "20000000001",
      issueDate: "2026-12-08",
      receiptType: "FACTURA",
      series: "F001",
      number: "00001234",
      currency: "PEN",
      totalAmount: "350.00",
    },
    effective: {
      issuerName: "Proveedor Comercial Sintético S.A.C.",
      issuerRuc: "20000000001",
      issueDate: "2026-12-08",
      receiptType: "FACTURA",
      series: "F001",
      number: "00001234",
      currency: "PEN",
      totalAmount: "350.00",
    },
    fieldEvidence: {
      "/issuerRuc": [{ page: 1, excerpt: "RUC 20000000001" }],
      "/totalAmount": [{ page: 1, excerpt: "IMPORTE TOTAL S/ 350.00" }],
    },
  },
];

export const MOCK_VALIDATION_SNAPSHOT: ValidationSnapshot = {
  revisionId: "00000000-0000-4000-8000-000000000202",
  runId: "00000000-0000-4000-8000-000000000601",
  inputSeq: 1,
  status: "READY",
  version: 4,
  findings: [
    {
      ruleId: "RN-R01",
      subjectKey: "expedient:EXP-SINT-0002",
      outcome: "PASS",
      severity: "BLOCK",
      message: "Slots obligatorios DOC-R01, DOC-R02 y DOC-R03 presentes en la revisión.",
    },
    {
      ruleId: "RN-R02",
      subjectKey: "amount:requested_vs_receipt",
      outcome: "PASS",
      severity: "BLOCK",
      message: "Diferencia absoluta de S/ 0.00 (≤ S/ 0.01 permitido por D06).",
    },
    {
      ruleId: "RN-R08",
      subjectKey: "doc:DOC-R02:/issuerRuc",
      outcome: "PASS",
      severity: "BLOCK",
      message: "RUC normalizado de 11 dígitos válido en formato (sin consulta SUNAT).",
    },
    {
      ruleId: "RN-R06",
      subjectKey: "duplicate:F001-00001234",
      outcome: "PENDING",
      severity: "WARN",
      message:
        "Alerta sintética de revisión humana: coincidencia informativa; nunca bloquea automáticamente sin nota humana.",
    },
  ],
};

export const MOCK_HISTORY: HistoryItem[] = [
  {
    at: "2026-12-09T17:00:00Z",
    actorKind: "HUMAN",
    eventType: "ExpedientCreated",
    fromState: null,
    toState: "BORRADOR",
    revisionId: null,
  },
  {
    at: "2026-12-09T17:25:00Z",
    actorKind: "HUMAN",
    eventType: "ExpedientSubmitted",
    fromState: "BORRADOR",
    toState: "PRESENTADO",
    revisionId: "00000000-0000-4000-8000-000000000202",
  },
  {
    at: "2026-12-09T17:25:08Z",
    actorKind: "SYSTEM",
    eventType: "IaProcessingStarted",
    fromState: "PRESENTADO",
    toState: "EN_PROCESAMIENTO_IA",
    revisionId: "00000000-0000-4000-8000-000000000202",
  },
  {
    at: "2026-12-09T17:25:22Z",
    actorKind: "SYSTEM",
    eventType: "IaProcessingCompleted",
    fromState: "EN_PROCESAMIENTO_IA",
    toState: "EN_EVALUACION",
    revisionId: "00000000-0000-4000-8000-000000000202",
  },
];

export const MOCK_NOTIFICATIONS_E05: NotificationListItem[] = [
  {
    id: "00000000-0000-4000-8000-000000000701",
    workflow: "WF-01",
    status: "ACCEPTED",
    createdAt: "2026-12-09T18:40:05Z",
    updatedAt: "2026-12-09T18:40:09Z",
  },
  {
    id: "00000000-0000-4000-8000-000000000702",
    workflow: "WF-03",
    status: "UNCERTAIN",
    createdAt: "2026-12-09T20:10:04Z",
    updatedAt: "2026-12-09T20:12:04Z",
  },
];

export const MOCK_RPA_JOBS_E06: RpaJobListItem[] = [
  {
    id: "00000000-0000-4000-8000-000000000305",
    expedientCode: "EXP-SINT-0005",
    status: "UNCERTAIN",
    version: 2,
    updatedAt: "2026-12-09T19:30:00Z",
    attemptId: "00000000-0000-4000-8000-000000000801",
    attemptNo: 1,
    mode: "RECONCILE",
  },
  {
    id: "00000000-0000-4000-8000-000000000306",
    expedientCode: "EXP-SINT-0006",
    status: "SUCCEEDED",
    version: 3,
    updatedAt: "2026-12-09T20:10:00Z",
    attemptId: "00000000-0000-4000-8000-000000000802",
    attemptNo: 1,
    mode: "REGISTER",
  },
];

export const MOCK_UNASSIGNED_QUEUE: AssignmentQueueItem[] = [
  {
    id: "00000000-0000-4000-8000-000000000101",
    code: "EXP-SINT-0001",
    procedureCode: "DF-01",
    state: "BORRADOR",
    version: 1,
    updatedAt: "2026-12-09T17:00:00Z",
  },
];

export const MOCK_USERS_E07: UserAdminView[] = [
  {
    id: MOCK_ACTORS.SOLICITANTE.id,
    login: "solicitante.sintetico",
    displayName: MOCK_ACTORS.SOLICITANTE.displayName,
    email: "solicitante.sintetico@example.test",
    role: "SOLICITANTE",
    isActive: true,
    version: 1,
    createdAt: "2026-12-01T14:00:00Z",
  },
  {
    id: MOCK_ACTORS.EVALUADOR.id,
    login: "evaluador.sintetico",
    displayName: MOCK_ACTORS.EVALUADOR.displayName,
    email: "evaluador.sintetico@example.test",
    role: "EVALUADOR",
    isActive: true,
    version: 2,
    createdAt: "2026-12-01T14:05:00Z",
  },
  {
    id: MOCK_ACTORS.ADMINISTRADOR.id,
    login: "admin.sintetico",
    displayName: MOCK_ACTORS.ADMINISTRADOR.displayName,
    email: "admin.sintetico@example.test",
    role: "ADMINISTRADOR",
    isActive: true,
    version: 1,
    createdAt: "2026-12-01T14:10:00Z",
  },
];

export const MOCK_AUDIT_E09: AuditItem[] = [
  {
    id: "00000000-0000-4000-8000-000000000901",
    action: "EXPEDIENT_CREATED",
    actorKind: "HUMAN",
    actorUserId: MOCK_ACTORS.SOLICITANTE.id,
    subjectId: "00000000-0000-4000-8000-000000000101",
    expedientId: "00000000-0000-4000-8000-000000000101",
    outcome: "SUCCESS",
    correlationId: "00000000-0000-4000-8000-000000000991",
    occurredAt: "2026-12-09T17:00:00Z",
  },
  {
    id: "00000000-0000-4000-8000-000000000902",
    action: "RPA_RETRY_REQUESTED",
    actorKind: "HUMAN",
    actorUserId: MOCK_ACTORS.ADMINISTRADOR.id,
    subjectId: "00000000-0000-4000-8000-000000000305",
    expedientId: "00000000-0000-4000-8000-000000000105",
    outcome: "SUCCESS",
    correlationId: "00000000-0000-4000-8000-000000000992",
    occurredAt: "2026-12-09T19:31:00Z",
  },
];

export const MOCK_DASHBOARD_SUMMARY: Record<"GLOBAL" | "ASSIGNED", DashboardSummary> = {
  GLOBAL: {
    total: 6,
    registered: 1,
    observed: 1,
    pending: 4,
    scope: "GLOBAL",
  },
  ASSIGNED: {
    total: 4,
    registered: 1,
    observed: 1,
    pending: 2,
    scope: "ASSIGNED",
  },
};
