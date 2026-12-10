import { z } from "zod";
import {
  DOCUMENT_MEDIA_TYPES,
  DOCUMENT_TYPES,
  HUMAN_ROLES,
  PROCEDURE_CODES,
  PUBLIC_STATES,
} from "@/types/contracts";

const uuidSchema = z.uuid();
const isoDateTimeSchema = z.string().datetime({ offset: true });
const isoDateSchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Fecha ISO YYYY-MM-DD inválida");
const decimalMoneySchema = z
  .string()
  .regex(/^-?(0|[1-9][0-9]{0,11})\.[0-9]{2}$/, "Importe decimal con 2 decimales requerido");
const decimalQuantitySchema = z
  .string()
  .regex(/^-?(0|[1-9][0-9]{0,11})(\.[0-9]{1,6})?$/, "Cantidad numérica válida requerida");
const currencySchema = z.string().regex(/^[A-Z]{3}$/, "Código de moneda ISO de 3 letras");
const jsonPointerSchema = z
  .string()
  .regex(/^\/(?:[^~/]|~[01])+(?:\/(?:[^~/]|~[01])+)*$/, "JSON Pointer RFC 6901 inválido");
const sha256Schema = z.string().regex(/^[a-f0-9]{64}$/, "Hash SHA-256 inválido");
const ruleIdSchema = z.string().regex(/^RN-[RC]?[0-9]{2,3}$/, "Identificador RN inválido");

export const strongEtagSchema = z
  .string()
  .regex(/^"v[1-9][0-9]*"$/, 'ETag fuerte debe cumplir el patrón "v{version}"');

export const publicStateSchema = z.enum(PUBLIC_STATES);
export const procedureCodeSchema = z.enum(PROCEDURE_CODES);
export const documentTypeSchema = z.enum(DOCUMENT_TYPES);
export const documentMediaTypeSchema = z.enum(DOCUMENT_MEDIA_TYPES);
export const humanRoleSchema = z.enum(HUMAN_ROLES);

export const apiErrorPayloadSchema = z
  .object({
    code: z.string().min(1).max(500),
    message: z.string().min(1).max(500),
    correlationId: uuidSchema,
    fields: z
      .array(
        z
          .object({
            field: z.string().min(1).max(500),
            code: z.string().min(1).max(500),
          })
          .strict(),
      )
      .optional(),
  })
  .strict();

export const actorSchema = z
  .object({
    id: uuidSchema,
    displayName: z.string().min(1).max(500),
    role: humanRoleSchema,
  })
  .strict();

export const loginRequestSchema = z
  .object({
    login: z.string().trim().min(1, "Ingresa tu usuario").max(254),
    password: z.string().min(1, "Ingresa tu contraseña").max(1024),
  })
  .strict();

export const loginResultSchema = z
  .object({
    accessToken: z.string().min(1),
    tokenType: z.literal("Bearer"),
    expiresInSeconds: z.literal(900),
    actor: actorSchema,
  })
  .strict();

export const procedureSchema = z
  .object({
    code: procedureCodeSchema,
    name: z.string().min(1).max(500),
    requiredDocuments: z.array(documentTypeSchema),
  })
  .strict();

export const proceduresSchema = z.array(procedureSchema);

export const createExpedientRequestSchema = z
  .object({
    procedureCode: procedureCodeSchema,
  })
  .strict();

export const rpaJobSchema = z
  .object({
    id: uuidSchema,
    status: z.enum(["PENDING", "RUNNING", "SUCCEEDED", "FAILED", "UNCERTAIN"]),
    version: z.number().int().min(1),
    externalCode: z.string().min(1).max(500).nullable(),
  })
  .strict()
  .superRefine((job, ctx) => {
    if (job.status === "SUCCEEDED" && (!job.externalCode || job.externalCode.trim().length === 0)) {
      ctx.addIssue({
        code: "custom",
        path: ["externalCode"],
        message: "Un trabajo RPA SUCCEEDED requiere externalCode no vacío",
      });
    }
  });

export const expedientSchema = z
  .object({
    id: uuidSchema,
    code: z.string().min(1).max(500),
    procedureCode: procedureCodeSchema,
    state: publicStateSchema,
    version: z.number().int().min(1),
    revisionId: uuidSchema.nullable(),
    assigneeId: uuidSchema.nullable(),
    updatedAt: isoDateTimeSchema,
    rpaJob: rpaJobSchema.optional(),
  })
  .strict();

export const expedientPageSchema = z
  .object({
    items: z.array(expedientSchema),
    nextCursor: z.string().min(1).max(500).nullable(),
  })
  .strict();

export const assignmentQueueItemSchema = z
  .object({
    id: uuidSchema,
    code: z.string().min(1).max(500),
    procedureCode: procedureCodeSchema,
    state: publicStateSchema,
    version: z.number().int().min(1),
    updatedAt: isoDateTimeSchema,
  })
  .strict();

export const assignmentQueuePageSchema = z
  .object({
    items: z.array(assignmentQueueItemSchema),
    nextCursor: z.string().min(1).max(512).nullable(),
  })
  .strict();

export const documentItemSchema = z
  .object({
    id: uuidSchema,
    docType: documentTypeSchema,
    version: z.number().int().min(1),
    mediaType: documentMediaTypeSchema,
    sizeBytes: z.number().int().min(1).max(10_000_000),
    sha256: sha256Schema,
    pages: z.number().int().min(1).max(10).nullable(),
    expedientVersion: z.number().int().min(1),
  })
  .strict()
  .superRefine((doc, ctx) => {
    if (doc.mediaType === "application/pdf" && doc.pages === null) {
      ctx.addIssue({
        code: "custom",
        path: ["pages"],
        message: "Un archivo PDF debe indicar cantidad de páginas (1-10)",
      });
    }
    if (doc.mediaType !== "application/pdf" && doc.pages !== null) {
      ctx.addIssue({
        code: "custom",
        path: ["pages"],
        message: "Las imágenes JPG/PNG deben informar pages = null",
      });
    }
  });

export const documentListItemSchema = z
  .object({
    id: uuidSchema,
    docType: documentTypeSchema,
    version: z.number().int().min(1),
    mediaType: documentMediaTypeSchema,
    sizeBytes: z.number().int().min(1).max(10_000_000),
    sha256: sha256Schema,
    pages: z.number().int().min(1).max(10).nullable(),
    originalName: z.string().min(1).max(500),
    uploadedAt: isoDateTimeSchema,
    active: z.boolean(),
  })
  .strict()
  .superRefine((doc, ctx) => {
    if (doc.mediaType === "application/pdf" && doc.pages === null) {
      ctx.addIssue({
        code: "custom",
        path: ["pages"],
        message: "Un archivo PDF debe indicar cantidad de páginas (1-10)",
      });
    }
    if (doc.mediaType !== "application/pdf" && doc.pages !== null) {
      ctx.addIssue({
        code: "custom",
        path: ["pages"],
        message: "Las imágenes JPG/PNG deben informar pages = null",
      });
    }
  });

export const documentPageSchema = z
  .object({
    items: z.array(documentListItemSchema),
    nextCursor: z.string().min(1).max(512).nullable(),
    expedientVersion: z.number().int().min(1),
  })
  .strict();

export const submitResultSchema = z
  .object({
    expedientId: uuidSchema,
    revisionId: uuidSchema,
    revisionNo: z.number().int().min(1),
    processingJobId: uuidSchema,
    state: z.literal("PRESENTADO"),
    version: z.number().int().min(1),
  })
  .strict();

export const processingStatusSchema = z.enum(["QUEUED", "RUNNING", "SUCCEEDED", "FAILED"]);

export const processingResultSchema = z
  .object({
    jobId: uuidSchema,
    revisionId: uuidSchema,
    status: processingStatusSchema,
    state: publicStateSchema,
    version: z.number().int().min(1),
  })
  .strict();

export const processingViewSchema = z
  .object({
    revisionId: uuidSchema.nullable(),
    jobId: uuidSchema.nullable(),
    status: processingStatusSchema.nullable(),
    state: publicStateSchema,
    version: z.number().int().min(1),
    recoverable: z.boolean(),
    updatedAt: isoDateTimeSchema,
  })
  .strict();

export const findingSchema = z
  .object({
    ruleId: ruleIdSchema,
    subjectKey: z.string().min(1).max(500),
    outcome: z.enum(["PASS", "FAIL", "PENDING", "NOT_APPLICABLE"]),
    severity: z.enum(["BLOCK", "WARN", "INFO", "ERR", "PEND"]),
    message: z.string().min(1).max(2000),
  })
  .strict();

export const validationSnapshotSchema = z
  .object({
    revisionId: uuidSchema.nullable(),
    runId: uuidSchema.nullable(),
    inputSeq: z.number().int().min(0),
    status: z.enum(["READY", "NOT_READY"]),
    findings: z.array(findingSchema),
    version: z.number().int().min(1),
  })
  .strict();

export const correctionRequestSchema = z
  .object({
    revisionId: uuidSchema,
    changes: z
      .array(
        z
          .object({
            field: jsonPointerSchema,
            value: z.union([
              z.string().min(1).max(500),
              z.number().int(),
              z.boolean(),
              z.null(),
              z.record(z.string(), z.unknown()),
              z.array(z.unknown()),
            ]),
          })
          .strict(),
      )
      .min(1)
      .max(50),
    reason: z.string().trim().min(1, "Ingresa el motivo de corrección").max(2000),
  })
  .strict();

export const correctionResultSchema = z
  .object({
    extractionId: uuidSchema,
    revisionId: uuidSchema,
    inputSeq: z.number().int().min(1),
    version: z.number().int().min(1),
  })
  .strict();

export const reviewRequestSchema = z
  .object({
    revisionId: uuidSchema,
    inputSeq: z.number().int().min(0),
    decision: z.enum(["APPROVE", "OBSERVE", "REJECT"]),
    reason: z
      .string()
      .trim()
      .min(1, "RN-013: Ingresa una razón humana no vacía")
      .max(2000)
      .optional(),
    duplicateReview: z
      .object({
        ruleId: z.literal("RN-R06"),
        note: z.string().trim().min(1).max(2000),
      })
      .strict()
      .optional(),
  })
  .strict()
  .superRefine((req, ctx) => {
    if (
      (req.decision === "OBSERVE" || req.decision === "REJECT") &&
      (!req.reason || req.reason.trim().length === 0)
    ) {
      ctx.addIssue({
        code: "custom",
        path: ["reason"],
        message: "RN-013: OBSERVE y REJECT exigen una razón humana no vacía",
      });
    }
  });

export const reviewResultSchema = z
  .object({
    reviewId: uuidSchema,
    expedientId: uuidSchema,
    revisionId: uuidSchema,
    state: z.enum(["OBSERVADO", "RECHAZADO", "PENDIENTE_REGISTRO"]),
    version: z.number().int().min(1),
    rpaJobId: uuidSchema.nullable(),
  })
  .strict();

export const historyItemSchema = z
  .object({
    at: isoDateTimeSchema,
    actorKind: z.enum(["HUMAN", "TECHNICAL", "SYSTEM"]),
    eventType: z.string().min(1).max(500),
    fromState: publicStateSchema.nullable(),
    toState: publicStateSchema.nullable(),
    revisionId: uuidSchema.nullable(),
    reason: z.string().min(1).max(2000).optional(),
  })
  .strict();

export const historyPageSchema = z
  .object({
    items: z.array(historyItemSchema),
    nextCursor: z.string().min(1).max(500).nullable(),
  })
  .strict();

const fieldEvidenceAnchorSchema = z
  .object({
    page: z.number().int().min(1).max(10),
    excerpt: z.string().min(1).max(240).nullable(),
  })
  .strict();

const fieldEvidenceMapSchema = z.record(
  jsonPointerSchema,
  z.array(fieldEvidenceAnchorSchema).min(1).max(10),
);

const nullableText = z.string().min(1).max(500).nullable();

export const docr01DataSchema = z
  .object({
    requester: nullableText,
    reason: nullableText,
    requestDate: isoDateSchema.nullable(),
    requestedAmount: decimalMoneySchema.nullable(),
    currency: currencySchema.nullable(),
  })
  .strict();

export const docr02DataSchema = z
  .object({
    issuerName: nullableText,
    issuerRuc: nullableText,
    issueDate: isoDateSchema.nullable(),
    receiptType: nullableText,
    series: nullableText,
    number: nullableText,
    currency: currencySchema.nullable(),
    totalAmount: decimalMoneySchema.nullable(),
  })
  .strict();

export const docr03DataSchema = z
  .object({
    paymentDate: isoDateSchema.nullable(),
    paidAmount: decimalMoneySchema.nullable(),
    operationReference: nullableText,
    currency: currencySchema.nullable(),
  })
  .strict();

export const docc01DataSchema = z
  .object({
    department: nullableText,
    requester: nullableText,
    justification: nullableText,
    budgetAmount: decimalMoneySchema.nullable(),
    currency: currencySchema.nullable(),
    items: z
      .array(
        z
          .object({
            sku: nullableText,
            name: nullableText,
            unit: nullableText,
            quantity: decimalQuantitySchema.nullable(),
          })
          .strict(),
      )
      .max(1000)
      .nullable(),
  })
  .strict();

export const docc02DataSchema = z
  .object({
    supplier: nullableText,
    supplierRuc: nullableText,
    issueDate: isoDateSchema.nullable(),
    validFrom: isoDateSchema.nullable(),
    validUntil: isoDateSchema.nullable(),
    currency: currencySchema.nullable(),
    items: z
      .array(
        z
          .object({
            sku: nullableText,
            name: nullableText,
            unit: nullableText,
            quantity: decimalQuantitySchema.nullable(),
            unitPrice: decimalQuantitySchema.nullable(),
            lineSubtotal: decimalMoneySchema.nullable(),
            lineTotal: decimalMoneySchema.nullable(),
            discountAmount: decimalMoneySchema.nullable(),
            taxAmount: decimalMoneySchema.nullable(),
            priceBasis: z.enum(["FINAL", "BEFORE_ADJUSTMENTS"]).nullable(),
          })
          .strict(),
      )
      .max(1000)
      .nullable(),
    subtotal: decimalMoneySchema.nullable(),
    discountAmount: decimalMoneySchema.nullable(),
    taxAmount: decimalMoneySchema.nullable(),
    totalAmount: decimalMoneySchema.nullable(),
  })
  .strict();

const extractionMetaShape = {
  id: uuidSchema,
  revisionId: uuidSchema,
  documentId: uuidSchema,
  inputSeq: z.number().int().min(1),
  schemaVersion: z.literal(1),
  fieldEvidence: fieldEvidenceMapSchema,
};

export const extractionViewSchema = z.discriminatedUnion("documentType", [
  z
    .object({
      ...extractionMetaShape,
      documentType: z.literal("DOC-R01"),
      original: docr01DataSchema,
      effective: docr01DataSchema,
    })
    .strict(),
  z
    .object({
      ...extractionMetaShape,
      documentType: z.literal("DOC-R02"),
      original: docr02DataSchema,
      effective: docr02DataSchema,
    })
    .strict(),
  z
    .object({
      ...extractionMetaShape,
      documentType: z.literal("DOC-R03"),
      original: docr03DataSchema,
      effective: docr03DataSchema,
    })
    .strict(),
  z
    .object({
      ...extractionMetaShape,
      documentType: z.literal("DOC-C01"),
      original: docc01DataSchema,
      effective: docc01DataSchema,
    })
    .strict(),
  z
    .object({
      ...extractionMetaShape,
      documentType: z.literal("DOC-C02"),
      original: docc02DataSchema,
      effective: docc02DataSchema,
    })
    .strict(),
]);

export const extractionPageSchema = z
  .object({
    items: z.array(extractionViewSchema),
    nextCursor: z.string().min(1).max(512).nullable(),
  })
  .strict();

export const notificationListItemSchema = z
  .object({
    id: uuidSchema,
    workflow: z.enum(["WF-01", "WF-02", "WF-03"]),
    status: z.enum(["PENDING", "DISPATCHING", "ACCEPTED", "FAILED", "UNCERTAIN"]),
    createdAt: isoDateTimeSchema,
    updatedAt: isoDateTimeSchema,
  })
  .strict();

export const notificationPageSchema = z
  .object({
    items: z.array(notificationListItemSchema),
    nextCursor: z.string().min(1).max(512).nullable(),
  })
  .strict();

export const rpaJobListItemSchema = z
  .object({
    id: uuidSchema,
    expedientCode: z.string().min(1).max(500),
    status: z.enum(["PENDING", "RUNNING", "SUCCEEDED", "FAILED", "UNCERTAIN"]),
    version: z.number().int().min(1),
    updatedAt: isoDateTimeSchema,
    attemptId: uuidSchema.nullable(),
    attemptNo: z.number().int().min(1).nullable(),
    mode: z.enum(["REGISTER", "RECONCILE"]).nullable(),
  })
  .strict();

export const rpaJobPageSchema = z
  .object({
    items: z.array(rpaJobListItemSchema),
    nextCursor: z.string().min(1).max(512).nullable(),
  })
  .strict();

export const rpaRetryRequestSchema = z
  .object({
    reason: z.string().trim().min(1, "Indica el motivo del reintento RPA").max(2000),
  })
  .strict();

export const dashboardSummarySchema = z
  .object({
    total: z.number().int().min(0),
    registered: z.number().int().min(0),
    observed: z.number().int().min(0),
    pending: z.number().int().min(0),
    scope: z.enum(["GLOBAL", "ASSIGNED"]),
  })
  .strict();

export const userAdminViewSchema = z
  .object({
    id: uuidSchema,
    login: z.string().min(1).max(254),
    displayName: z.string().min(1).max(500),
    email: z.email().max(254).nullable(),
    role: humanRoleSchema,
    isActive: z.boolean(),
    version: z.number().int().min(1),
    createdAt: isoDateTimeSchema,
  })
  .strict();

export const userCreateRequestSchema = z
  .object({
    login: z.string().trim().min(1, "Ingresa el login").max(254),
    displayName: z.string().trim().min(1, "Ingresa el nombre visible").max(500),
    email: z.email("Correo inválido").max(254).nullable().optional(),
    role: humanRoleSchema,
    initialPassword: z
      .string()
      .min(8, "La contraseña inicial debe tener al menos 8 caracteres")
      .max(1024),
  })
  .strict();

export const userUpdateRequestSchema = z
  .object({
    displayName: z.string().trim().min(1).max(500).optional(),
    email: z.email().max(254).nullable().optional(),
    role: humanRoleSchema.optional(),
    isActive: z.boolean().optional(),
  })
  .strict()
  .refine((data) => Object.keys(data).length >= 1, {
    message: "Debes indicar al menos un campo a actualizar",
  });

export const userPageSchema = z
  .object({
    items: z.array(userAdminViewSchema),
    nextCursor: z.string().min(1).max(512).nullable(),
  })
  .strict();

export const assignmentRequestSchema = z
  .object({
    assigneeId: uuidSchema,
    reason: z.string().trim().min(1, "Indica el motivo de la asignación").max(500),
  })
  .strict();

export const assignmentResultSchema = z
  .object({
    id: uuidSchema,
    assigneeId: uuidSchema,
    version: z.number().int().min(1),
    updatedAt: isoDateTimeSchema,
  })
  .strict();

export const auditItemSchema = z
  .object({
    id: uuidSchema,
    action: z.string().min(1).max(500),
    actorKind: z.enum(["HUMAN", "TECHNICAL", "INTERNAL"]),
    actorUserId: uuidSchema.nullable(),
    subjectId: uuidSchema.nullable(),
    expedientId: uuidSchema.nullable(),
    outcome: z.string().min(1).max(500),
    correlationId: uuidSchema,
    occurredAt: isoDateTimeSchema,
  })
  .strict();

export const auditPageSchema = z
  .object({
    items: z.array(auditItemSchema),
    nextCursor: z.string().min(1).max(512).nullable(),
  })
  .strict();

export const healthResponseSchema = z
  .object({
    status: z.literal("ok"),
  })
  .strict();
