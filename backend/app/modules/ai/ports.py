"""Internal AI processing port, DTOs, and normalized failure classes (ai-schemas/README.md).

The domain layer depends ONLY on this port and never on `google-genai` SDK types.
"""

from dataclasses import dataclass, field
from typing import Protocol

from app.core.constants import AllowedMediaType, DocumentType
from app.modules.ai.contracts import BaseExtractionContract, ClassificationResultContract


@dataclass(frozen=True)
class TokenUsage:
    """Optional provider token usage counters (never containing document content or PII)."""

    prompt_tokens: int | None = None
    output_tokens: int | None = None
    thought_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(frozen=True)
class PreparedDocumentInput:
    """Hybrid digital/multimodal representation prepared from custody bytes outside SQLite."""

    document_id: str
    revision_id: str
    attempt_id: str
    expected_doc_type: DocumentType
    media_type: AllowedMediaType
    page_count: int
    extraction_mode: str  # "DIGITAL_TEXT" | "MULTIMODAL_BYTES"
    page_texts: tuple[str, ...] = field(default_factory=tuple)
    raw_bytes: bytes | None = None


@dataclass(frozen=True)
class ClassificationOutcome:
    """Validated classification contract paired with optional provider usage telemetry."""

    contract: ClassificationResultContract
    usage: TokenUsage = field(default_factory=TokenUsage)


@dataclass(frozen=True)
class ExtractionOutcome:
    """Validated extraction contract paired with optional provider usage telemetry."""

    contract: BaseExtractionContract
    usage: TokenUsage = field(default_factory=TokenUsage)


class AiProcessingError(Exception):
    """Base normalized error raised by the AI adapter."""

    def __init__(
        self,
        *,
        code: str,
        retryable: bool,
        retry_after_seconds: float | None = None,
        detail: str = "",
    ) -> None:
        super().__init__(detail or code)
        self.code = code
        self.retryable = retryable
        self.retry_after_seconds = retry_after_seconds


class AiTransientError(AiProcessingError):
    """Recoverable provider/network/timeout/429/5xx error eligible for scheduled retry."""

    def __init__(
        self,
        *,
        code: str = "TRANSIENT_PROVIDER",
        retry_after_seconds: float | None = None,
        detail: str = "",
    ) -> None:
        super().__init__(
            code=code,
            retryable=True,
            retry_after_seconds=retry_after_seconds,
            detail=detail,
        )


class AiPermanentError(AiProcessingError):
    """Non-retryable configuration, incompatible document, or invalid schema error."""

    def __init__(
        self,
        *,
        code: str,
        detail: str = "",
    ) -> None:
        super().__init__(
            code=code,
            retryable=False,
            retry_after_seconds=None,
            detail=detail,
        )


class DocumentAiPort(Protocol):
    """Port implemented by GeminiDocumentAiAdapter (or synthetic test doubles in unit tests)."""

    def classify_document(
        self,
        prepared: PreparedDocumentInput,
        *,
        timeout_seconds: float,
    ) -> ClassificationOutcome: ...

    def extract_document(
        self,
        prepared: PreparedDocumentInput,
        *,
        doc_type: DocumentType,
        timeout_seconds: float,
    ) -> ExtractionOutcome: ...
