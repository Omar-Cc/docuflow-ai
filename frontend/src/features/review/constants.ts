import type {
  DocumentType,
  Finding,
  FindingOutcome,
  FindingSeverity,
  NotificationStatus,
  NotificationWorkflow,
  ProcessingStatus,
  ReviewDecision,
  RpaJobStatus,
  ValidationSnapshot,
} from "@/types/contracts";

export const PROCESSING_STATUS_LABELS: Record<ProcessingStatus, string> = {
  QUEUED: "En cola",
  RUNNING: "Procesando con IA",
  SUCCEEDED: "Completado",
  FAILED: "Error de procesamiento",
};

export const FINDING_OUTCOME_LABELS: Record<FindingOutcome, string> = {
  PASS: "Conforme",
  FAIL: "No conforme",
  PENDING: "Pendiente",
  NOT_APPLICABLE: "No aplica",
};

export const FINDING_SEVERITY_LABELS: Record<FindingSeverity, string> = {
  BLOCK: "Bloqueante",
  WARN: "Alerta",
  INFO: "Informativa",
  ERR: "Guarda técnica",
  PEND: "Revisión requerida",
};

export const REVIEW_DECISION_LABELS: Record<ReviewDecision, string> = {
  APPROVE: "Aprobar expediente",
  OBSERVE: "Observar expediente",
  REJECT: "Rechazar expediente",
};

export const RPA_STATUS_LABELS: Record<RpaJobStatus, string> = {
  PENDING: "Pendiente de ejecución",
  RUNNING: "Registro en proceso",
  SUCCEEDED: "Registrado en portal",
  FAILED: "Fallo confirmado",
  UNCERTAIN: "Resultado incierto (conciliar)",
};

export const NOTIFICATION_WORKFLOW_LABELS: Record<NotificationWorkflow, string> = {
  "WF-01": "WF-01 · Notificación de observación",
  "WF-02": "WF-02 · Notificación de rechazo",
  "WF-03": "WF-03 · Confirmación de registro",
};

export const NOTIFICATION_STATUS_LABELS: Record<NotificationStatus, string> = {
  PENDING: "Pendiente",
  DISPATCHING: "En despacho",
  ACCEPTED: "Aceptado por Resend",
  FAILED: "Fallo de envío",
  UNCERTAIN: "Resultado incierto",
};

export const BUSINESS_RULE_NAMES: Record<string, string> = {
  "RN-001": "Identificadores únicos del servidor",
  "RN-002": "Tipo de trámite vigente (DF-01 / DF-02)",
  "RN-003": "Propiedad y alcance de acceso",
  "RN-004": "Integridad de archivo (PDF/JPG/PNG, tamaño y páginas)",
  "RN-005": "Presentación con documentos faltantes",
  "RN-006": "Versionado documental append-only",
  "RN-007": "Conformidad estructural de salida IA",
  "RN-008": "Evidencia documental trazable",
  "RN-009": "Campos ilegibles o ausentes marcados como pendientes",
  "RN-010": "Corrección humana trazable y revalidación obligatoria",
  "RN-011": "Aprobación sujeta a conformidad de reglas obligatorias",
  "RN-012": "Decisión exclusiva de actor humano autorizado",
  "RN-013": "Motivo humano obligatorio para observar o rechazar",
  "RN-014": "Subsanación en estado observado con nueva revisión",
  "RN-015": "Creación atómica de tarea RPA al aprobar",
  "RN-016": "Unicidad y conciliación en portal legacy",
  "RN-017": "Preservación de aprobación ante error RPA",
  "RN-018": "Confirmación oficial y código externo para registrar",
  "RN-019": "Independencia del estado de correo respecto al expediente",
  "RN-020": "Auditoría transaccional obligatoria",
  "RN-R01": "Documentos obligatorios de reembolso (DOC-R01, R02 y R03)",
  "RN-R02": "Consistencia entre monto solicitado y comprobante (± S/ 0.01)",
  "RN-R03": "Consistencia entre constancia de pago y comprobante (± S/ 0.01)",
  "RN-R04": "Fechas documentales no posteriores a la presentación (Lima)",
  "RN-R05": "Importes obligatorios estrictamente positivos (> 0)",
  "RN-R06": "Alerta de posible duplicidad de comprobante",
  "RN-R07": "Identidad legible del emisor",
  "RN-R08": "Formato de RUC de 11 dígitos",
  "RN-C01": "Documentos obligatorios de adquisición (DOC-C01 y C02)",
  "RN-C02": "Vigencia de cotización a la fecha de decisión (Lima)",
  "RN-C03": "Coincidencia de partidas y cantidades entre solicitud y cotización",
  "RN-C04": "Total cotizado dentro del presupuesto aprobado (sin tolerancia)",
  "RN-C05": "Cantidades y precios unitarios estrictamente positivos (> 0)",
  "RN-C06": "Consistencia aritmética de cotización (± S/ 0.01)",
  "RN-C07": "Identidad, RUC y datos documentales del proveedor",
};

export interface ScalarFieldDescriptor {
  readonly key: string;
  readonly pointer: string;
  readonly label: string;
  readonly inputHint?: string;
}

export const EXTRACTION_SCALAR_FIELDS: Record<DocumentType, readonly ScalarFieldDescriptor[]> = {
  "DOC-R01": [
    { key: "requester", pointer: "/requester", label: "Solicitante" },
    { key: "reason", pointer: "/reason", label: "Motivo del gasto" },
    {
      key: "requestDate",
      pointer: "/requestDate",
      label: "Fecha de solicitud",
      inputHint: "YYYY-MM-DD",
    },
    {
      key: "requestedAmount",
      pointer: "/requestedAmount",
      label: "Monto solicitado",
      inputHint: "Ej. 350.00",
    },
    { key: "currency", pointer: "/currency", label: "Moneda", inputHint: "PEN" },
  ],
  "DOC-R02": [
    { key: "issuerName", pointer: "/issuerName", label: "Nombre / razón social del emisor" },
    { key: "issuerRuc", pointer: "/issuerRuc", label: "RUC del emisor", inputHint: "11 dígitos" },
    {
      key: "issueDate",
      pointer: "/issueDate",
      label: "Fecha de emisión",
      inputHint: "YYYY-MM-DD",
    },
    { key: "receiptType", pointer: "/receiptType", label: "Tipo de comprobante" },
    { key: "series", pointer: "/series", label: "Serie" },
    { key: "number", pointer: "/number", label: "Número" },
    { key: "currency", pointer: "/currency", label: "Moneda", inputHint: "PEN" },
    {
      key: "totalAmount",
      pointer: "/totalAmount",
      label: "Importe total",
      inputHint: "Ej. 350.00",
    },
  ],
  "DOC-R03": [
    {
      key: "paymentDate",
      pointer: "/paymentDate",
      label: "Fecha de pago",
      inputHint: "YYYY-MM-DD",
    },
    {
      key: "paidAmount",
      pointer: "/paidAmount",
      label: "Importe pagado",
      inputHint: "Ej. 350.00",
    },
    { key: "operationReference", pointer: "/operationReference", label: "Referencia de operación" },
    { key: "currency", pointer: "/currency", label: "Moneda", inputHint: "PEN" },
  ],
  "DOC-C01": [
    { key: "department", pointer: "/department", label: "Área / departamento" },
    { key: "requester", pointer: "/requester", label: "Solicitante" },
    { key: "justification", pointer: "/justification", label: "Justificación" },
    {
      key: "budgetAmount",
      pointer: "/budgetAmount",
      label: "Presupuesto aprobado",
      inputHint: "Ej. 500.00",
    },
    { key: "currency", pointer: "/currency", label: "Moneda", inputHint: "PEN" },
  ],
  "DOC-C02": [
    { key: "supplier", pointer: "/supplier", label: "Proveedor" },
    {
      key: "supplierRuc",
      pointer: "/supplierRuc",
      label: "RUC del proveedor",
      inputHint: "11 dígitos",
    },
    {
      key: "issueDate",
      pointer: "/issueDate",
      label: "Fecha de emisión",
      inputHint: "YYYY-MM-DD",
    },
    {
      key: "validFrom",
      pointer: "/validFrom",
      label: "Vigencia desde",
      inputHint: "YYYY-MM-DD",
    },
    {
      key: "validUntil",
      pointer: "/validUntil",
      label: "Vigencia hasta",
      inputHint: "YYYY-MM-DD",
    },
    { key: "currency", pointer: "/currency", label: "Moneda", inputHint: "PEN" },
    { key: "subtotal", pointer: "/subtotal", label: "Subtotal", inputHint: "Ej. 400.00" },
    {
      key: "discountAmount",
      pointer: "/discountAmount",
      label: "Descuento",
      inputHint: "Ej. 0.00",
    },
    { key: "taxAmount", pointer: "/taxAmount", label: "Impuesto (IGV)", inputHint: "Ej. 72.00" },
    {
      key: "totalAmount",
      pointer: "/totalAmount",
      label: "Importe total cotizado",
      inputHint: "Ej. 472.00",
    },
  ],
};

export function getRuleDisplayName(ruleId: string): string {
  return BUSINESS_RULE_NAMES[ruleId] ?? ruleId;
}

export function isProcessingActiveState(
  publicState: string | undefined,
  processingStatus: ProcessingStatus | null | undefined,
): boolean {
  if (publicState === "PRESENTADO" || publicState === "EN_PROCESAMIENTO_IA") {
    return processingStatus !== "FAILED" && processingStatus !== "SUCCEEDED";
  }
  return processingStatus === "QUEUED" || processingStatus === "RUNNING";
}

export function isBlockingFinding(finding: Finding): boolean {
  return (
    (finding.severity === "BLOCK" || finding.severity === "ERR") &&
    (finding.outcome === "FAIL" || finding.outcome === "PENDING")
  );
}

export function hasDuplicateAlert(snapshot: ValidationSnapshot | null): boolean {
  if (!snapshot) {
    return false;
  }
  return snapshot.findings.some(
    (f) => f.ruleId === "RN-R06" && f.outcome !== "PASS" && f.outcome !== "NOT_APPLICABLE",
  );
}
