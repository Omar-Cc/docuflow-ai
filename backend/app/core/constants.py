"""Frozen v1.0.0 domain enums and technical limits for DocuFlow AI.

All values are strictly bound to docs/contracts/manifest-v1.0.0.json
(openapi.yaml, data-model.md, state-machine.md, business-rules.md,
authorization-matrix.md, integration-events.md, rpa-contract.md,
notification-contract.md).
"""

from enum import StrEnum

CONTRACT_VERSION = "1.0.0"

# File custody limits (D12 / A06)
MAX_DOCUMENT_SIZE_BYTES = 10_000_000
MIN_DOCUMENT_SIZE_BYTES = 1
MIN_PDF_PAGES = 1
MAX_PDF_PAGES = 10

# Exact monetary limits (D06 / A06)
INT64_MIN = -(2**63)
INT64_MAX = (2**63) - 1
MONETARY_COLUMN_MINOR_MIN = -99_999_999_999_999
MONETARY_COLUMN_MINOR_MAX = 99_999_999_999_999
DECIMAL_INTERMEDIATE_PRECISION = 50
MAX_LINE_ITEMS = 1000
MONETARY_TOLERANCE_MINOR = 1
CURRENCY_PEN = "PEN"


class AppEnvironment(StrEnum):
    LOCAL = "local"
    TEST = "test"
    CI = "ci"
    INTEGRATION = "integration"


class HumanRole(StrEnum):
    SOLICITANTE = "SOLICITANTE"
    EVALUADOR = "EVALUADOR"
    ADMINISTRADOR = "ADMINISTRADOR"


class ProcedureCode(StrEnum):
    DF_01 = "DF-01"
    DF_02 = "DF-02"


class DocumentType(StrEnum):
    DOC_R01 = "DOC-R01"
    DOC_R02 = "DOC-R02"
    DOC_R03 = "DOC-R03"
    DOC_C01 = "DOC-C01"
    DOC_C02 = "DOC-C02"


class AllowedMediaType(StrEnum):
    PDF = "application/pdf"
    JPEG = "image/jpeg"
    PNG = "image/png"


class PublicState(StrEnum):
    BORRADOR = "BORRADOR"
    PRESENTADO = "PRESENTADO"
    EN_PROCESAMIENTO_IA = "EN_PROCESAMIENTO_IA"
    EN_EVALUACION = "EN_EVALUACION"
    OBSERVADO = "OBSERVADO"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"
    PENDIENTE_REGISTRO = "PENDIENTE_REGISTRO"
    REGISTRO_EN_PROCESO = "REGISTRO_EN_PROCESO"
    ERROR_RPA = "ERROR_RPA"
    REGISTRADO = "REGISTRADO"


class ProcessingJobStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class ValidationOutcome(StrEnum):
    PASS = "PASS"  # noqa: S105
    FAIL = "FAIL"
    PENDING = "PENDING"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class ValidationSeverity(StrEnum):
    BLOCK = "BLOCK"
    WARN = "WARN"
    INFO = "INFO"
    ERR = "ERR"
    PEND = "PEND"


class ReviewDecision(StrEnum):
    APPROVE = "APPROVE"
    OBSERVE = "OBSERVE"
    REJECT = "REJECT"


class AutomationJobStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    UNCERTAIN = "UNCERTAIN"


class AutomationMode(StrEnum):
    REGISTER = "REGISTER"
    RECONCILE = "RECONCILE"


class AutomationOutcome(StrEnum):
    REGISTERED = "REGISTERED"
    FAILED = "FAILED"
    UNCERTAIN = "UNCERTAIN"


class WorkflowEventType(StrEnum):
    EXPEDIENT_CREATED = "ExpedientCreated"
    EXPEDIENT_SUBMITTED = "ExpedientSubmitted"
    IA_PROCESSING_STARTED = "IaProcessingStarted"
    IA_PROCESSING_COMPLETED = "IaProcessingCompleted"
    REVIEW_DECIDED = "ReviewDecided"
    RPA_TASK_QUEUED = "RpaTaskQueued"
    RPA_CLAIMED = "RpaClaimed"
    RPA_FAILED = "RpaFailed"
    RPA_UNCERTAIN = "RpaUncertain"
    RPA_RETRY_REQUESTED = "RpaRetryRequested"
    RPA_REGISTERED = "RpaRegistered"


class NotificationWorkflow(StrEnum):
    WF_01 = "WF-01"
    WF_02 = "WF-02"
    WF_03 = "WF-03"


class NotificationStatus(StrEnum):
    PENDING = "PENDING"
    DISPATCHING = "DISPATCHING"
    ACCEPTED = "ACCEPTED"
    FAILED = "FAILED"
    UNCERTAIN = "UNCERTAIN"


class NotificationOutcome(StrEnum):
    ACCEPTED = "ACCEPTED"
    FAILED = "FAILED"
    UNCERTAIN = "UNCERTAIN"


class OutboxState(StrEnum):
    READY = "READY"
    LEASED = "LEASED"
    DISPATCHED = "DISPATCHED"
    HELD = "HELD"


class AuditActorKind(StrEnum):
    HUMAN = "HUMAN"
    TECHNICAL = "TECHNICAL"
    INTERNAL = "INTERNAL"
