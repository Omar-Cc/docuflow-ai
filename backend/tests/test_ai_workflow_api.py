"""End-to-end tests for Block A APIs, durable AI worker, retries, leases, and RBAC (IMP-013–017)."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.constants import DocumentType, ProcessingJobStatus, PublicState
from app.core.time import format_utc_iso, utc_now
from app.db.models import ProcessingAttempt, ProcessingJob
from app.main import create_app
from app.modules.ai.contracts import (
    CLASSIFIER_PROMPT_VERSION,
    EXTRACTION_CONTRACT_BY_DOC_TYPE,
    PROMPT_VERSION_BY_DOC_TYPE,
    ClassificationResultContract,
)
from app.modules.ai.ports import (
    AiPermanentError,
    AiTransientError,
    ClassificationOutcome,
    ExtractionOutcome,
    PreparedDocumentInput,
    TokenUsage,
)
from tests.document_fixtures import (
    EVAL_2_PASSWORD,
    SOL_2_PASSWORD,
    SYNTHETIC_CREDS,
    build_synthetic_pdf,
    create_draft,
    login_headers,
    seed_custody_world,
)


class StubDocumentAiPort:
    """Explicit synthetic AI port test double (mock for deterministic unit tests)."""

    def __init__(
        self,
        *,
        fail_sequence: list[Exception] | None = None,
        override_classification: dict[DocumentType, str | None] | None = None,
        override_data: dict[DocumentType, dict[str, Any]] | None = None,
    ) -> None:
        self.fail_sequence = list(fail_sequence or [])
        self.override_classification = dict(override_classification or {})
        self.override_data = dict(override_data or {})
        self.classify_calls = 0
        self.extract_calls = 0

    def classify_document(
        self,
        prepared: PreparedDocumentInput,
        *,
        timeout_seconds: float,
    ) -> ClassificationOutcome:
        self.classify_calls += 1
        if self.fail_sequence:
            raise self.fail_sequence.pop(0)
        resolved_type: str | None = self.override_classification.get(
            prepared.expected_doc_type,
            prepared.expected_doc_type.value,
        )
        reason = "CLASSIFIED" if resolved_type is not None else "AMBIGUOUS"
        contract = ClassificationResultContract.model_validate(
            {
                "schemaVersion": 1,
                "documentId": prepared.document_id,
                "revisionId": prepared.revision_id,
                "attemptId": prepared.attempt_id,
                "model": "gemini-3.1-flash-lite",
                "promptVersion": CLASSIFIER_PROMPT_VERSION,
                "documentType": resolved_type,
                "reason": reason,
                "evidence": [{"page": 1, "excerpt": f"Synthetic {resolved_type or 'unknown'}"}],
            }
        )
        return ClassificationOutcome(
            contract=contract,
            usage=TokenUsage(prompt_tokens=100, output_tokens=20, total_tokens=120),
        )

    def extract_document(
        self,
        prepared: PreparedDocumentInput,
        *,
        doc_type: DocumentType,
        timeout_seconds: float,
    ) -> ExtractionOutcome:
        self.extract_calls += 1
        if self.fail_sequence:
            raise self.fail_sequence.pop(0)

        defaults: dict[DocumentType, dict[str, Any]] = {
            DocumentType.DOC_R01: {
                "requester": "Solicitante Sintético",
                "reason": "Gasto operativo",
                "requestDate": "2026-12-08",
                "requestedAmount": "350.00",
                "currency": "PEN",
            },
            DocumentType.DOC_R02: {
                "issuerName": "Proveedor Sintético S.A.C.",
                "issuerRuc": "20123456789",
                "issueDate": "2026-12-08",
                "receiptType": "FACTURA",
                "series": "F001",
                "number": "0001",
                "currency": "PEN",
                "totalAmount": "350.00",
            },
            DocumentType.DOC_R03: {
                "paymentDate": "2026-12-08",
                "paidAmount": "350.00",
                "operationReference": "OP-SINT-001",
                "currency": "PEN",
            },
            DocumentType.DOC_C01: {
                "department": "Operaciones",
                "requester": "Solicitante Sintético",
                "justification": "Reposición",
                "budgetAmount": "500.00",
                "currency": "PEN",
                "items": [{"sku": "SKU-1", "name": "Papel", "unit": "caja", "quantity": "10"}],
            },
            DocumentType.DOC_C02: {
                "supplier": "Insumos Sintéticos S.A.C.",
                "supplierRuc": "20987654321",
                "issueDate": "2026-12-08",
                "validFrom": None,
                "validUntil": "2027-12-31",
                "currency": "PEN",
                "items": [
                    {
                        "sku": "SKU-1",
                        "name": "Papel",
                        "unit": "caja",
                        "quantity": "10",
                        "unitPrice": "45.00",
                        "lineSubtotal": "450.00",
                        "lineTotal": "450.00",
                        "discountAmount": None,
                        "taxAmount": None,
                        "priceBasis": "FINAL",
                    }
                ],
                "subtotal": "450.00",
                "discountAmount": None,
                "taxAmount": None,
                "totalAmount": "450.00",
            },
        }
        data = self.override_data.get(doc_type, defaults[doc_type])
        envelope = {
            "schemaVersion": 1,
            "documentType": doc_type.value,
            "documentId": prepared.document_id,
            "revisionId": prepared.revision_id,
            "attemptId": prepared.attempt_id,
            "model": "gemini-3.1-flash-lite",
            "promptVersion": PROMPT_VERSION_BY_DOC_TYPE[doc_type],
            "data": data,
            "fieldEvidence": {},
            "unknownFields": [],
        }
        contract = EXTRACTION_CONTRACT_BY_DOC_TYPE[doc_type].model_validate(envelope)
        return ExtractionOutcome(
            contract=contract,
            usage=TokenUsage(prompt_tokens=200, output_tokens=50, total_tokens=250),
        )


def _upload_doc(
    client: TestClient,
    headers: dict[str, str],
    expedient_id: str,
    etag: str,
    doc_type: str,
) -> str:
    pdf = build_synthetic_pdf(text_prefix=f"Synthetic {doc_type} Content S/ 350.00 2026-12-08")
    resp = client.post(
        f"/api/v1/expedients/{expedient_id}/documents",
        headers={**headers, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        data={"docType": doc_type},
        files={"file": (f"{doc_type}.pdf", pdf, "application/pdf")},
    )
    assert resp.status_code == 201
    return resp.headers["etag"]


def test_submit_worker_publish_extractions_validations_and_rbac(test_settings: Settings) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        sol2_h = login_headers(client, "solicitante2.sintetico", SOL_2_PASSWORD)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        eval2_h = login_headers(client, "evaluador2.sintetico", EVAL_2_PASSWORD)

        exp_id, etag = create_draft(client, sol_h, "DF-01")
        etag = _upload_doc(client, sol_h, exp_id, etag, "DOC-R01")
        etag = _upload_doc(client, sol_h, exp_id, etag, "DOC-R02")
        # Intentionally omit DOC-R03 to verify RN-005 (submit allowed with missing slots)

        # Processing & validations before submit
        proc_before = client.get(f"/api/v1/expedients/{exp_id}/processing", headers=sol_h)
        assert proc_before.status_code == 200
        assert proc_before.json()["jobId"] is None
        assert proc_before.json()["status"] is None
        assert proc_before.json()["recoverable"] is False

        val_before = client.get(f"/api/v1/expedients/{exp_id}/validations", headers=sol_h)
        assert val_before.status_code == 200
        assert val_before.json()["status"] == "NOT_READY"

        # Non-owner & evaluator cannot submit
        assert (
            client.post(
                f"/api/v1/expedients/{exp_id}/submit",
                headers={**sol2_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/api/v1/expedients/{exp_id}/submit",
                headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            ).status_code
            == 403
        )

        # Submit with idempotency replay
        submit_key = str(uuid.uuid4())
        sub1 = client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": submit_key},
        )
        assert sub1.status_code == 202
        body1 = sub1.json()
        assert body1["state"] == "PRESENTADO"
        assert body1["revisionNo"] == 1
        assert "etag" in sub1.headers

        sub2 = client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": submit_key},
        )
        assert sub2.status_code == 202
        assert sub2.json() == body1

        # Run internal worker once -> PRESENTADO -> EN_PROCESAMIENTO_IA -> EN_EVALUACION
        assert app.state.ai_worker.process_next_job() is True
        assert stub.classify_calls == 2
        assert stub.extract_calls == 2

        proc_after = client.get(f"/api/v1/expedients/{exp_id}/processing", headers=sol_h)
        assert proc_after.status_code == 200
        assert proc_after.json()["status"] == "SUCCEEDED"
        assert proc_after.json()["state"] == "EN_EVALUACION"

        # Extractions E04 RBAC: solicitante -> 403, unassigned evaluator -> 404, assigned -> 200
        assert (
            client.get(f"/api/v1/expedients/{exp_id}/extractions", headers=sol_h).status_code == 403
        )
        assert (
            client.get(f"/api/v1/expedients/{exp_id}/extractions", headers=eval2_h).status_code
            == 404
        )
        ext_resp = client.get(f"/api/v1/expedients/{exp_id}/extractions", headers=eval_h)
        assert ext_resp.status_code == 200
        ext_items = ext_resp.json()["items"]
        assert len(ext_items) == 2
        assert {it["documentType"] for it in ext_items} == {"DOC-R01", "DOC-R02"}
        assert all(it["original"] == it["effective"] for it in ext_items)

        # Validations READY; RN-R01 PENDING because DOC-R03 missing
        val_after = client.get(f"/api/v1/expedients/{exp_id}/validations", headers=eval_h)
        assert val_after.status_code == 200
        val_body = val_after.json()
        assert val_body["status"] == "READY"
        assert val_body["inputSeq"] == 1
        by_rule = {f["ruleId"]: f for f in val_body["findings"]}
        assert by_rule["RN-R01"]["outcome"] == "PENDING"
        assert by_rule["RN-R02"]["outcome"] == "PASS"


def test_transient_retries_exhaustion_admin_process_and_lease_recovery(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    # 3 transient errors exhaust 1 initial + 2 auto retries -> FAILED (recoverable=True)
    stub = StubDocumentAiPort(
        fail_sequence=[
            AiTransientError(code="TIMEOUT", detail="t1"),
            AiTransientError(code="TRANSIENT_PROVIDER", detail="t2"),
            AiTransientError(code="TRANSIENT_PROVIDER", detail="t3"),
        ]
    )
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        admin_h = login_headers(
            client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
        )
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)

        exp_id, etag = create_draft(client, sol_h, "DF-01")
        etag = _upload_doc(client, sol_h, exp_id, etag, "DOC-R01")
        sub = client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        )
        assert sub.status_code == 202
        job_id = sub.json()["processingJobId"]

        # Attempt 1 -> REQUEUED
        assert app.state.ai_worker.process_next_job() is True
        # Fast-forward available_at for deterministic retry execution
        past_iso = format_utc_iso(utc_now() - timedelta(seconds=10))
        with app.state.db.transaction_scope() as session:
            job = session.get(ProcessingJob, job_id)
            assert job is not None and job.status == ProcessingJobStatus.QUEUED.value
            job.available_at = past_iso

        # Attempt 2 -> REQUEUED
        assert app.state.ai_worker.process_next_job() is True
        with app.state.db.transaction_scope() as session:
            job = session.get(ProcessingJob, job_id)
            assert job is not None and job.status == ProcessingJobStatus.QUEUED.value
            job.available_at = past_iso

        # Attempt 3 -> FAILED (recoverable)
        assert app.state.ai_worker.process_next_job() is True
        proc_failed = client.get(f"/api/v1/expedients/{exp_id}/processing", headers=sol_h).json()
        assert proc_failed["status"] == "FAILED"
        assert proc_failed["state"] == "EN_PROCESAMIENTO_IA"
        assert proc_failed["recoverable"] is True

        # Non-admin cannot call /process
        assert (
            client.post(
                f"/api/v1/expedients/{exp_id}/process",
                headers={
                    **eval_h,
                    "If-Match": f'"v{proc_failed["version"]}"',
                    "Idempotency-Key": str(uuid.uuid4()),
                },
            ).status_code
            == 403
        )

        # Admin calls /process -> re-queues SAME job (status=QUEUED) without erasing attempt history
        requeue = client.post(
            f"/api/v1/expedients/{exp_id}/process",
            headers={
                **admin_h,
                "If-Match": f'"v{proc_failed["version"]}"',
                "Idempotency-Key": str(uuid.uuid4()),
            },
        )
        assert requeue.status_code == 202
        assert requeue.json()["jobId"] == job_id
        assert requeue.json()["status"] == "QUEUED"

        # Now attempt 4 succeeds!
        assert app.state.ai_worker.process_next_job() is True
        proc_ok = client.get(f"/api/v1/expedients/{exp_id}/processing", headers=sol_h).json()
        assert proc_ok["status"] == "SUCCEEDED"
        assert proc_ok["state"] == "EN_EVALUACION"


def test_expired_lease_recovered_on_restart_and_stale_attempt_cannot_publish(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        exp_id, etag = create_draft(client, sol_h, "DF-01")
        etag = _upload_doc(client, sol_h, exp_id, etag, "DOC-R01")
        sub = client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        )
        assert sub.status_code == 202

        claimed = app.state.ai_worker.claim_next_job()
        assert claimed is not None

        # Expire lease artificially to simulate worker stall / crash
        expired_iso = format_utc_iso(utc_now() - timedelta(seconds=60))
        with app.state.db.transaction_scope() as session:
            att = session.get(ProcessingAttempt, claimed.attempt_id)
            assert att is not None
            att.lease_until = expired_iso

        # Stale attempt tries to publish -> MUST BE DISCARDED!
        extractions, discrepancies = app.state.ai_worker._execute_claimed_attempt(claimed)
        published = app.state.ai_worker._publish_success(claimed, extractions, discrepancies)
        assert published is False

        # Startup/periodic recovery re-queues expired lease
        recovered = app.state.ai_worker.recover_expired_leases()
        assert recovered == 1

        with app.state.db.transaction_scope() as session:
            job = session.get(ProcessingJob, claimed.job_id)
            assert job is not None
            assert job.status == ProcessingJobStatus.QUEUED.value
            job.available_at = expired_iso

        # Fresh attempt claims & publishes cleanly
        assert app.state.ai_worker.process_next_job() is True
        exp_view = client.get(f"/api/v1/expedients/{exp_id}", headers=sol_h).json()
        assert exp_view["state"] == PublicState.EN_EVALUACION.value


def test_classification_mismatch_creates_rn008_discrepancy_and_skips_incompatible_extraction(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    # Slot DOC-R01 uploaded, but AI classifies it as DOC-R02 -> discrepancy RN-008, no extraction!
    stub = StubDocumentAiPort(override_classification={DocumentType.DOC_R01: "DOC-R02"})
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        exp_id, etag = create_draft(client, sol_h, "DF-01")
        etag = _upload_doc(client, sol_h, exp_id, etag, "DOC-R01")
        sub = client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        )
        assert sub.status_code == 202
        assert app.state.ai_worker.process_next_job() is True
        assert stub.classify_calls == 1
        assert stub.extract_calls == 0  # Incompatible extraction skipped!

        vals = client.get(f"/api/v1/expedients/{exp_id}/validations", headers=eval_h).json()
        rules = {f["ruleId"]: f for f in vals["findings"]}
        assert "RN-008" in rules
        assert rules["RN-008"]["outcome"] == "PENDING"
        assert rules["RN-008"]["severity"] == "PEND"


def test_permanent_ai_error_marks_job_failed_without_retrying(test_settings: Settings) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort(fail_sequence=[AiPermanentError(code="INVALID_OUTPUT", detail="bad")])
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        exp_id, etag = create_draft(client, sol_h, "DF-01")
        etag = _upload_doc(client, sol_h, exp_id, etag, "DOC-R01")
        client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        )
        assert app.state.ai_worker.process_next_job() is True
        view = client.get(f"/api/v1/expedients/{exp_id}/processing", headers=sol_h).json()
        assert view["status"] == "FAILED"
        assert view["recoverable"] is True
        assert view["state"] == "EN_PROCESAMIENTO_IA"
