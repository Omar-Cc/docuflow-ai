"""Google Gemini (`google-genai`) adapter implementing DocumentAiPort (IMP-014 / D09 / A10).

Invariants:
- Single authorized AI provider (Google Gemini); zero fallback to other providers or models.
- Uses `settings.gemini_model` (default `gemini-3.1-flash-lite`) with `ThinkingLevel.MINIMAL`.
- Structured Outputs via `response_mime_type="application/json"` and `response_json_schema`.
- Disables SDK-internal blind retries (`attempts=1`) so DocuFlow's durable worker owns all
  timeouts, leases, and scheduled retries (A07).
- Local Pydantic Draft 2020-12 contracts + page bounds checks remain authoritative (RN-007).
- Never logs `GEMINI_API_KEY`, raw document bytes, or raw model text.
"""

from __future__ import annotations

import json
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from pydantic import ValidationError

from app.core.config import Settings
from app.core.constants import DocumentType
from app.core.logging import get_logger
from app.modules.ai.contracts import (
    CLASSIFIER_PROMPT_VERSION,
    EXTRACTION_CONTRACT_BY_DOC_TYPE,
    PROMPT_VERSION_BY_DOC_TYPE,
    ClassificationResultContract,
    build_gemini_classification_schema,
    build_gemini_extraction_schema,
    validate_classification_pages,
    validate_extraction_pages,
)
from app.modules.ai.ports import (
    AiPermanentError,
    AiTransientError,
    ClassificationOutcome,
    ExtractionOutcome,
    PreparedDocumentInput,
    TokenUsage,
)
from app.modules.ai.prompts import (
    CLASSIFIER_SYSTEM_INSTRUCTION,
    CLASSIFIER_USER_PROMPT,
    get_extractor_system_instruction,
    get_extractor_user_prompt,
)

logger = get_logger(__name__)


def _extract_usage(response: Any) -> TokenUsage:
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        return TokenUsage()
    prompt_tokens = getattr(usage, "prompt_token_count", None)
    output_tokens = getattr(usage, "candidates_token_count", None)
    thought_tokens = getattr(usage, "thoughts_token_count", None)
    total_tokens = getattr(usage, "total_token_count", None)
    return TokenUsage(
        prompt_tokens=int(prompt_tokens) if isinstance(prompt_tokens, int) else None,
        output_tokens=int(output_tokens) if isinstance(output_tokens, int) else None,
        thought_tokens=int(thought_tokens) if isinstance(thought_tokens, int) else None,
        total_tokens=int(total_tokens) if isinstance(total_tokens, int) else None,
    )


def _extract_retry_after_seconds(exc: Exception) -> float | None:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    raw = headers.get("retry-after") or headers.get("Retry-After")
    if raw is None:
        return None
    try:
        parsed = float(str(raw).strip())
        return parsed if parsed > 0 else None
    except ValueError:
        return None


def _build_document_parts(prepared: PreparedDocumentInput, user_prompt: str) -> list[Any]:
    parts: list[Any] = [user_prompt]
    if prepared.extraction_mode == "DIGITAL_TEXT":
        delimited_pages = [
            f"--- PAGE {idx} ---\n{text}" for idx, text in enumerate(prepared.page_texts, start=1)
        ]
        parts.append(
            "DOCUMENTO_DIGITAL_NO_CONFIABLE_INICIO\n"
            + "\n\n".join(delimited_pages)
            + "\nDOCUMENTO_DIGITAL_NO_CONFIABLE_FIN"
        )
    else:
        if not prepared.raw_bytes:
            raise AiPermanentError(
                code="INVALID_DOCUMENT",
                detail="Bytes multimodales ausentes para extracción.",
            )
        parts.append(
            genai_types.Part.from_bytes(
                data=prepared.raw_bytes,
                mime_type=prepared.media_type.value,
            )
        )
    return parts


def _convert_field_evidence_entries(raw_entries: Any) -> dict[str, list[dict[str, Any]]]:
    """Convert projected list `[{field, items}]` into internal map `{pointer: [EvidenceRef]}`."""
    if isinstance(raw_entries, dict):
        return raw_entries
    if not isinstance(raw_entries, list):
        raise ValueError("fieldEvidence debe ser lista o mapa válido.")

    mapped: dict[str, list[dict[str, Any]]] = {}
    for entry in raw_entries:
        if not isinstance(entry, dict):
            raise ValueError("Elemento de fieldEvidence debe ser un objeto.")
        field_ptr = entry.get("field")
        items = entry.get("items")
        if not isinstance(field_ptr, str) or not isinstance(items, list) or not items:
            raise ValueError("Elemento de fieldEvidence incompleto o vacío.")
        cleaned_items: list[dict[str, Any]] = []
        for item in items[:10]:
            if not isinstance(item, dict):
                raise ValueError("Referencia de evidencia inválida.")
            excerpt = item.get("excerpt")
            if isinstance(excerpt, str):
                stripped = excerpt.strip()
                excerpt = stripped[:240] if stripped else None
            cleaned_items.append({"page": item.get("page"), "excerpt": excerpt})
        if field_ptr in mapped:
            mapped[field_ptr] = (mapped[field_ptr] + cleaned_items)[:10]
        else:
            mapped[field_ptr] = cleaned_items
    return mapped


class GeminiDocumentAiAdapter:
    """Real Google Gemini adapter via `google-genai` SDK (no fallback, MINIMAL thinking)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _require_api_key(self) -> str:
        secret = self._settings.gemini_api_key
        if secret is None or not secret.get_secret_value().strip():
            raise AiPermanentError(
                code="AUTH_CONFIGURATION",
                detail="GEMINI_API_KEY no configurada.",
            )
        return secret.get_secret_value().strip()

    def _invoke_structured(
        self,
        *,
        system_instruction: str,
        contents: list[Any],
        response_json_schema: dict[str, Any],
        timeout_seconds: float,
    ) -> tuple[dict[str, Any], TokenUsage]:
        api_key = self._require_api_key()
        timeout_ms = max(1000, int(timeout_seconds * 1000))

        try:
            client = genai.Client(
                api_key=api_key,
                http_options=genai_types.HttpOptions(
                    timeout=timeout_ms,
                    retry_options=genai_types.HttpRetryOptions(attempts=1),
                ),
            )
            config = genai_types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.0,
                response_mime_type="application/json",
                response_json_schema=response_json_schema,
                thinking_config=genai_types.ThinkingConfig(
                    thinking_level=genai_types.ThinkingLevel.MINIMAL,
                ),
            )
            response = client.models.generate_content(
                model=self._settings.gemini_model,
                contents=contents,
                config=config,
            )
        except genai_errors.APIError as exc:
            status_code = getattr(exc, "code", None)
            if status_code in {401, 403}:
                raise AiPermanentError(
                    code="AUTH_CONFIGURATION",
                    detail=f"Error de autenticación Gemini HTTP {status_code}.",
                ) from exc
            if status_code == 429:
                raise AiTransientError(
                    code="TRANSIENT_PROVIDER",
                    retry_after_seconds=_extract_retry_after_seconds(exc),
                    detail="Cuota temporalmente excedida en Gemini (HTTP 429).",
                ) from exc
            if status_code in {408, 500, 502, 503, 504}:
                raise AiTransientError(
                    code="TRANSIENT_PROVIDER",
                    detail=f"Error transitorio Gemini HTTP {status_code}.",
                ) from exc
            raise AiPermanentError(
                code="INVALID_DOCUMENT",
                detail=f"Rechazo del proveedor Gemini HTTP {status_code}.",
            ) from exc
        except TimeoutError as exc:
            raise AiTransientError(code="TIMEOUT", detail="Timeout llamando a Gemini.") from exc
        except Exception as exc:
            exc_name = type(exc).__name__.lower()
            if "timeout" in exc_name:
                raise AiTransientError(code="TIMEOUT", detail="Timeout de transporte.") from exc
            if any(k in exc_name for k in ("connect", "network", "transport", "remote", "http")):
                raise AiTransientError(
                    code="TRANSIENT_PROVIDER",
                    detail=f"Error de red/transporte: {type(exc).__name__}",
                ) from exc
            raise AiPermanentError(
                code="INVALID_OUTPUT",
                detail=f"Fallo inesperado del adaptador Gemini: {type(exc).__name__}",
            ) from exc

        usage = _extract_usage(response)
        raw_text = getattr(response, "text", None)
        if not isinstance(raw_text, str) or not raw_text.strip():
            raise AiPermanentError(code="INVALID_OUTPUT", detail="Respuesta vacía del proveedor.")

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise AiPermanentError(
                code="INVALID_OUTPUT",
                detail="Respuesta del proveedor no es JSON válido.",
            ) from exc

        if not isinstance(parsed, dict):
            raise AiPermanentError(
                code="INVALID_OUTPUT",
                detail="Respuesta JSON del proveedor no es un objeto.",
            )
        return parsed, usage

    def classify_document(
        self,
        prepared: PreparedDocumentInput,
        *,
        timeout_seconds: float,
    ) -> ClassificationOutcome:
        """Execute zero-shot classification and validate strictly against local Pydantic schema."""
        contents = _build_document_parts(prepared, CLASSIFIER_USER_PROMPT)
        raw_payload, usage = self._invoke_structured(
            system_instruction=CLASSIFIER_SYSTEM_INSTRUCTION,
            contents=contents,
            response_json_schema=build_gemini_classification_schema(),
            timeout_seconds=timeout_seconds,
        )

        # Sanitize excerpts to contract max length <= 240 without altering facts
        raw_evidence = raw_payload.get("evidence")
        normalized_evidence: list[dict[str, Any]] = []
        if isinstance(raw_evidence, list):
            for item in raw_evidence[:10]:
                if isinstance(item, dict):
                    excerpt = item.get("excerpt")
                    if isinstance(excerpt, str):
                        stripped = excerpt.strip()
                        excerpt = stripped[:240] if stripped else None
                    normalized_evidence.append({"page": item.get("page"), "excerpt": excerpt})
        else:
            raise AiPermanentError(code="INVALID_OUTPUT", detail="evidence debe ser lista.")

        envelope = {
            "schemaVersion": 1,
            "documentId": prepared.document_id,
            "revisionId": prepared.revision_id,
            "attemptId": prepared.attempt_id,
            "model": self._settings.gemini_model,
            "promptVersion": CLASSIFIER_PROMPT_VERSION,
            "documentType": raw_payload.get("documentType"),
            "reason": raw_payload.get("reason"),
            "evidence": normalized_evidence,
        }
        try:
            contract = ClassificationResultContract.model_validate(envelope)
            validate_classification_pages(contract, max_pages=prepared.page_count)
        except (ValidationError, ValueError) as exc:
            logger.warning(
                "Gemini classification output failed strict contract validation",
                extra={
                    "event": "ai_classification_invalid_output",
                    "document_id": prepared.document_id,
                    "attempt_id": prepared.attempt_id,
                    "error_type": type(exc).__name__,
                },
            )
            raise AiPermanentError(
                code="INVALID_OUTPUT",
                detail="La clasificación incumple el esquema contractual v1.",
            ) from exc

        return ClassificationOutcome(contract=contract, usage=usage)

    def extract_document(
        self,
        prepared: PreparedDocumentInput,
        *,
        doc_type: DocumentType,
        timeout_seconds: float,
    ) -> ExtractionOutcome:
        """Execute few-shot extraction for `doc_type` and validate strictly via Pydantic."""
        contents = _build_document_parts(prepared, get_extractor_user_prompt(doc_type))
        raw_payload, usage = self._invoke_structured(
            system_instruction=get_extractor_system_instruction(),
            contents=contents,
            response_json_schema=build_gemini_extraction_schema(doc_type),
            timeout_seconds=timeout_seconds,
        )

        try:
            field_evidence = _convert_field_evidence_entries(raw_payload.get("fieldEvidence"))
            envelope = {
                "schemaVersion": 1,
                "documentType": doc_type.value,
                "documentId": prepared.document_id,
                "revisionId": prepared.revision_id,
                "attemptId": prepared.attempt_id,
                "model": self._settings.gemini_model,
                "promptVersion": PROMPT_VERSION_BY_DOC_TYPE[doc_type],
                "data": raw_payload.get("data"),
                "fieldEvidence": field_evidence,
                "unknownFields": raw_payload.get("unknownFields"),
            }
            contract_cls = EXTRACTION_CONTRACT_BY_DOC_TYPE[doc_type]
            contract = contract_cls.model_validate(envelope)
            validate_extraction_pages(contract, max_pages=prepared.page_count)
        except (ValidationError, ValueError) as exc:
            logger.warning(
                "Gemini extraction output failed strict contract validation",
                extra={
                    "event": "ai_extraction_invalid_output",
                    "document_id": prepared.document_id,
                    "doc_type": doc_type.value,
                    "attempt_id": prepared.attempt_id,
                    "error_type": type(exc).__name__,
                },
            )
            raise AiPermanentError(
                code="INVALID_OUTPUT",
                detail="La extracción incumple el esquema contractual v1.",
            ) from exc

        return ExtractionOutcome(contract=contract, usage=usage)
