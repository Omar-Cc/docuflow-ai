import type {
  DocumentMediaType,
  DocumentType,
  HistoryActorKind,
  ProcedureCode,
} from "@/types/contracts";

export const MAX_DOCUMENT_SIZE_BYTES = 10_000_000;
export const MAX_PDF_PAGES = 10;

export const ALLOWED_DOCUMENT_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png"] as const;
export const ALLOWED_DOCUMENT_ACCEPT = ".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png";

export const ALLOWED_DOCUMENT_MIME_SET = new Set<string>([
  "application/pdf",
  "image/jpeg",
  "image/png",
]);

const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function isValidUuid(value: string): boolean {
  return UUID_REGEX.test(value.trim());
}

export interface ProcedureMetadata {
  readonly description: string;
  readonly summaryHint: string;
}

export const PROCEDURE_METADATA: Record<ProcedureCode, ProcedureMetadata> = {
  "DF-01": {
    description:
      "Registra una solicitud de reembolso de gastos administrativos junto con su comprobante y constancia de pago.",
    summaryHint: "Requiere 3 documentos obligatorios antes de su futura presentación.",
  },
  "DF-02": {
    description:
      "Registra una solicitud de adquisición o compra administrativa respaldada con la cotización del proveedor.",
    summaryHint: "Requiere 2 documentos obligatorios antes de su futura presentación.",
  },
};

export interface DocumentSlotMetadata {
  readonly label: string;
  readonly description: string;
}

export const DOCUMENT_SLOT_METADATA: Record<DocumentType, DocumentSlotMetadata> = {
  "DOC-R01": {
    label: "Solicitud de reembolso",
    description: "Formato o carta de solicitud con el motivo y el importe solicitado.",
  },
  "DOC-R02": {
    label: "Comprobante de gasto",
    description: "Factura, boleta o comprobante que sustenta el gasto realizado.",
  },
  "DOC-R03": {
    label: "Constancia de pago",
    description: "Voucher, transferencia o constancia que acredita el pago efectuado.",
  },
  "DOC-C01": {
    label: "Solicitud de compra",
    description: "Requerimiento formal con el detalle de bienes o servicios y presupuesto.",
  },
  "DOC-C02": {
    label: "Cotización",
    description: "Propuesta comercial emitida por el proveedor con importes y vigencia.",
  },
};

export const MEDIA_TYPE_LABELS: Record<DocumentMediaType, string> = {
  "application/pdf": "Documento PDF",
  "image/jpeg": "Imagen JPEG",
  "image/png": "Imagen PNG",
};

export const HISTORY_ACTOR_LABELS: Record<HistoryActorKind, string> = {
  HUMAN: "Usuario",
  TECHNICAL: "Servicio técnico",
  SYSTEM: "Sistema",
};

const HISTORY_EVENT_LABELS: Record<string, string> = {
  ExpedientCreated: "Expediente creado en borrador",
  ExpedientSubmitted: "Expediente presentado",
  IaProcessingStarted: "Procesamiento documental iniciado",
  IaProcessingCompleted: "Procesamiento documental completado",
  ReviewDecided: "Decisión de evaluación registrada",
  RpaTaskQueued: "Registro automatizado en cola",
  RpaClaimed: "Registro automatizado en ejecución",
  RpaRegistered: "Expediente registrado en portal externo",
  RpaFailed: "Error en registro automatizado",
  RpaUncertain: "Resultado incierto en registro automatizado",
  RpaRetryRequested: "Reintento de registro automatizado solicitado",
};

export function getHistoryEventLabel(eventType: string): string {
  return HISTORY_EVENT_LABELS[eventType] ?? eventType;
}

export function isEditableStateForApplicant(state: string): boolean {
  return state === "BORRADOR" || state === "OBSERVADO";
}
