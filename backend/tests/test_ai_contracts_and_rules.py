"""Tests for AI Draft 2020-12 Pydantic contracts, hybrid prep, and DF-01/DF-02 rule engines."""

from __future__ import annotations

import copy
import json
import uuid
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from app.core.constants import (
    AllowedMediaType,
    DocumentType,
    PublicState,
    ValidationOutcome,
    ValidationSeverity,
)
from app.core.errors import MonetaryOverflowError
from app.core.time import format_utc_iso, utc_now
from app.db.models import Document, DocumentRevision, Expedient, RevisionDocument
from app.db.session import DatabaseManager
from app.modules.ai.contracts import (
    EXTRACTION_CONTRACT_BY_DOC_TYPE,
    ClassificationResultContract,
    compute_commercial_key,
    validate_extraction_pages,
)
from app.modules.ai.hybrid import prepare_document_input
from app.modules.validation.rules_df01 import evaluate_df01_rules
from app.modules.validation.rules_df02 import evaluate_df02_rules
from tests.document_fixtures import (
    SOL_1_ID,
    build_synthetic_image,
    build_synthetic_pdf,
    seed_custody_world,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_PATH = REPO_ROOT / "docs" / "contracts" / "ai-schemas" / "examples.json"


def _load_contract_examples() -> dict[str, Any]:
    return json.loads(EXAMPLES_PATH.read_text(encoding="utf-8"))


def test_all_six_frozen_contract_examples_validate_strictly() -> None:
    examples = _load_contract_examples()
    cls_contract = ClassificationResultContract.model_validate(examples["classification"])
    assert cls_contract.documentType == "DOC-R01"
    assert cls_contract.reason == "CLASSIFIED"

    for doc_type_str, payload in examples["extractions"].items():
        doc_type = DocumentType(doc_type_str)
        contract_cls = EXTRACTION_CONTRACT_BY_DOC_TYPE[doc_type]
        parsed = contract_cls.model_validate(payload)
        assert parsed.documentType == doc_type_str
        validate_extraction_pages(parsed, max_pages=1)


def test_ai_contracts_reject_invalid_money_unknown_nonnull_and_oob_pages() -> None:
    examples = _load_contract_examples()

    # Numeric float instead of string in monetary field -> rejected (RN-007)
    bad_r01 = copy.deepcopy(examples["extractions"]["DOC-R01"])
    bad_r01["data"]["requestedAmount"] = 350.0
    with pytest.raises(ValidationError):
        EXTRACTION_CONTRACT_BY_DOC_TYPE[DocumentType.DOC_R01].model_validate(bad_r01)

    # unknownFields referencing a non-null field -> rejected
    bad_unknown = copy.deepcopy(examples["extractions"]["DOC-R01"])
    bad_unknown["unknownFields"] = [{"field": "/requestedAmount", "reason": "MISSING"}]
    with pytest.raises(ValidationError):
        EXTRACTION_CONTRACT_BY_DOC_TYPE[DocumentType.DOC_R01].model_validate(bad_unknown)

    # Out-of-bounds page in fieldEvidence -> rejected
    bad_page = copy.deepcopy(examples["extractions"]["DOC-R01"])
    bad_page["fieldEvidence"]["/requestedAmount"][0]["page"] = 3
    parsed = EXTRACTION_CONTRACT_BY_DOC_TYPE[DocumentType.DOC_R01].model_validate(bad_page)
    with pytest.raises(ValueError, match="página 3"):
        validate_extraction_pages(parsed, max_pages=1)

    # Classification null documentType with CLASSIFIED reason -> rejected
    bad_cls = copy.deepcopy(examples["classification"])
    bad_cls["documentType"] = None
    bad_cls["reason"] = "CLASSIFIED"
    with pytest.raises(ValidationError):
        ClassificationResultContract.model_validate(bad_cls)


def test_hybrid_preparation_distinguishes_digital_pdf_and_multimodal_image() -> None:
    pdf_bytes = build_synthetic_pdf(
        pages=1,
        text_prefix="SOLICITUD DE REEMBOLSO S/ 350.00 Solicitante Sintetico 2026-12-08",
    )
    prepared_pdf = prepare_document_input(
        document_id=str(uuid.uuid4()),
        revision_id=str(uuid.uuid4()),
        attempt_id=str(uuid.uuid4()),
        expected_doc_type=DocumentType.DOC_R01,
        media_type=AllowedMediaType.PDF,
        pages=1,
        raw_bytes=pdf_bytes,
    )
    assert prepared_pdf.extraction_mode == "DIGITAL_TEXT"
    assert prepared_pdf.page_count == 1
    assert "350.00" in prepared_pdf.page_texts[0]

    png_bytes = build_synthetic_image(fmt="PNG")
    prepared_png = prepare_document_input(
        document_id=str(uuid.uuid4()),
        revision_id=str(uuid.uuid4()),
        attempt_id=str(uuid.uuid4()),
        expected_doc_type=DocumentType.DOC_R02,
        media_type=AllowedMediaType.PNG,
        pages=None,
        raw_bytes=png_bytes,
    )
    assert prepared_png.extraction_mode == "MULTIMODAL_BYTES"
    assert prepared_png.raw_bytes == png_bytes


def _fake_doc(doc_type: DocumentType, sha256: str = "a" * 64) -> Document:
    return Document(
        id=str(uuid.uuid4()),
        expedient_id=str(uuid.uuid4()),
        procedure_code="DF-01" if doc_type.value.startswith("DOC-R") else "DF-02",
        doc_type=doc_type.value,
        version_no=1,
        storage_key=f"blobs/{uuid.uuid4()}.pdf",
        original_name=f"{doc_type.value}.pdf",
        sha256=sha256,
        media_type="application/pdf",
        size_bytes=1024,
        pages=1,
        uploaded_by=SOL_1_ID,
        uploaded_at=format_utc_iso(utc_now()),
    )


def test_df01_rules_pass_tolerance_and_fail_edge_cases(
    test_settings: Any,
    db_manager: DatabaseManager,
) -> None:
    seed_custody_world(test_settings)
    rev_docs = {
        DocumentType.DOC_R01: _fake_doc(DocumentType.DOC_R01, "1" * 64),
        DocumentType.DOC_R02: _fake_doc(DocumentType.DOC_R02, "2" * 64),
        DocumentType.DOC_R03: _fake_doc(DocumentType.DOC_R03, "3" * 64),
    }
    valid_data = {
        DocumentType.DOC_R01: {
            "requester": "Solicitante Sintético",
            "reason": "Movilidad",
            "requestDate": "2026-12-08",
            "requestedAmount": "350.01",  # 1 cent diff vs 350.00 -> PASS
            "currency": "PEN",
        },
        DocumentType.DOC_R02: {
            "issuerName": "Comercio Sintético S.A.C.",
            "issuerRuc": "20123456789",
            "issueDate": "2026-12-08",
            "receiptType": "FACTURA",
            "series": "F001",
            "number": "0001",
            "currency": "PEN",
            "totalAmount": "350.00",
        },
        DocumentType.DOC_R03: {
            "paymentDate": "2026-12-09",
            "paidAmount": "349.99",  # 1 cent diff vs 350.00 -> PASS
            "operationReference": "OP-100",
            "currency": "PEN",
        },
    }

    with db_manager.read_session() as session:
        out = evaluate_df01_rules(
            session,
            expedient_id=str(uuid.uuid4()),
            submission_local_date=date(2026, 12, 9),
            revision_documents=rev_docs,
            effective_by_type=valid_data,
        )

    by_rule = {f.rule_id: f for f in out.findings}
    assert len(by_rule) == 8
    for rid in ("RN-R01", "RN-R02", "RN-R03", "RN-R04", "RN-R05", "RN-R06", "RN-R07", "RN-R08"):
        assert by_rule[rid].outcome == ValidationOutcome.PASS, f"{rid} failed: {by_rule[rid]}"

    # Negative edge cases: 2 cents diff, future date, zero amount, invalid 10-digit RUC
    bad_data = copy.deepcopy(valid_data)
    bad_data[DocumentType.DOC_R01]["requestedAmount"] = "350.02"
    bad_data[DocumentType.DOC_R03]["paidAmount"] = "0.00"
    bad_data[DocumentType.DOC_R02]["issueDate"] = "2026-12-10"
    bad_data[DocumentType.DOC_R02]["issuerRuc"] = "2012345678"
    with db_manager.read_session() as session:
        out_bad = evaluate_df01_rules(
            session,
            expedient_id=str(uuid.uuid4()),
            submission_local_date=date(2026, 12, 9),
            revision_documents=rev_docs,
            effective_by_type=bad_data,
        )
    bad_by_rule = {f.rule_id: f for f in out_bad.findings}
    assert bad_by_rule["RN-R02"].outcome == ValidationOutcome.FAIL
    assert bad_by_rule["RN-R03"].outcome == ValidationOutcome.FAIL
    assert bad_by_rule["RN-R04"].outcome == ValidationOutcome.FAIL
    assert bad_by_rule["RN-R05"].outcome == ValidationOutcome.FAIL
    assert bad_by_rule["RN-R08"].outcome == ValidationOutcome.FAIL


def test_rn_r06_duplicate_detection_warns_only_for_other_non_draft_expedients(
    test_settings: Any,
    db_manager: DatabaseManager,
) -> None:
    seed_custody_world(test_settings)
    now_iso = format_utc_iso(utc_now())
    other_exp_id = str(uuid.uuid4())
    other_rev_id = str(uuid.uuid4())
    other_doc_id = str(uuid.uuid4())
    dup_hash = "d" * 64

    with db_manager.transaction_scope() as session:
        exp = Expedient(
            id=other_exp_id,
            code="EXP-2026-009999",
            procedure_code="DF-01",
            owner_id=SOL_1_ID,
            assignee_id=None,
            state=PublicState.PRESENTADO.value,
            version=2,
            current_revision_no=None,
            effective_input_seq=0,
            created_at=now_iso,
            updated_at=now_iso,
        )
        session.add(exp)
        session.flush()
        rev = DocumentRevision(
            id=other_rev_id,
            expedient_id=other_exp_id,
            revision_no=1,
            submitted_by=SOL_1_ID,
            submitted_at=now_iso,
        )
        session.add(rev)
        session.flush()
        exp.current_revision_no = 1
        doc = Document(
            id=other_doc_id,
            expedient_id=other_exp_id,
            procedure_code="DF-01",
            doc_type="DOC-R02",
            version_no=1,
            storage_key=f"blobs/{other_doc_id}.pdf",
            original_name="r02.pdf",
            sha256=dup_hash,
            media_type="application/pdf",
            size_bytes=512,
            pages=1,
            uploaded_by=SOL_1_ID,
            uploaded_at=now_iso,
        )
        session.add(doc)
        session.flush()
        session.add(
            RevisionDocument(
                revision_id=other_rev_id,
                expedient_id=other_exp_id,
                doc_type="DOC-R02",
                document_id=other_doc_id,
            )
        )
        session.flush()

    r02_data = {
        "issuerName": "Emisor",
        "issuerRuc": "20123456789",
        "issueDate": "2026-12-08",
        "receiptType": "FACTURA",
        "series": "F001",
        "number": "0001",
        "currency": "PEN",
        "totalAmount": "100.00",
    }
    assert compute_commercial_key(DocumentType.DOC_R02, r02_data) == "20123456789|FACTURA|F001|0001"

    # Another expedient with same hash -> WARN FAIL
    with db_manager.read_session() as session:
        out_other = evaluate_df01_rules(
            session,
            expedient_id=str(uuid.uuid4()),
            submission_local_date=date(2026, 12, 9),
            revision_documents={DocumentType.DOC_R02: _fake_doc(DocumentType.DOC_R02, dup_hash)},
            effective_by_type={DocumentType.DOC_R02: r02_data},
        )
    r06_other = next(f for f in out_other.findings if f.rule_id == "RN-R06")
    assert r06_other.outcome == ValidationOutcome.FAIL
    assert r06_other.severity == ValidationSeverity.WARN
    assert "HASH_IDENTICO" in r06_other.evidence["matchTypes"]

    # Own expedient excluded -> PASS
    with db_manager.read_session() as session:
        out_self = evaluate_df01_rules(
            session,
            expedient_id=other_exp_id,
            submission_local_date=date(2026, 12, 9),
            revision_documents={DocumentType.DOC_R02: _fake_doc(DocumentType.DOC_R02, dup_hash)},
            effective_by_type={DocumentType.DOC_R02: r02_data},
        )
    r06_self = next(f for f in out_self.findings if f.rule_id == "RN-R06")
    assert r06_self.outcome == ValidationOutcome.PASS


def test_df02_rules_consolidation_strict_budget_validity_and_decimal_arithmetic() -> None:
    rev_docs = {
        DocumentType.DOC_C01: _fake_doc(DocumentType.DOC_C01),
        DocumentType.DOC_C02: _fake_doc(DocumentType.DOC_C02),
    }
    valid_data = {
        DocumentType.DOC_C01: {
            "department": "TI",
            "requester": "Solicitante Sintético",
            "justification": "Reposición",
            "budgetAmount": "7.50",
            "currency": "PEN",
            "items": [
                {"sku": "SKU-01", "name": "Insumo A", "unit": "u", "quantity": "1.125"},
                {"sku": "SKU-01", "name": "Insumo A", "unit": "u", "quantity": "2.000"},
            ],
        },
        DocumentType.DOC_C02: {
            "supplier": "Proveedor Sintético S.A.C.",
            "supplierRuc": "20987654321",
            "issueDate": "2026-12-08",
            "validFrom": "2026-12-08",
            "validUntil": "2026-12-09",
            "currency": "PEN",
            "items": [
                {
                    "sku": "SKU-01",
                    "name": "Insumo A",
                    "unit": "u",
                    "quantity": "3.125",  # Consolidated 1.125 + 2.000 == 3.125 -> PASS
                    "unitPrice": "2.345678",  # 3.125 * 2.345678 = 7.33024375 -> 7.33
                    "lineSubtotal": "7.34",  # 1 cent diff -> PASS
                    "lineTotal": "7.33",
                    "discountAmount": None,
                    "taxAmount": None,
                    "priceBasis": "FINAL",
                }
            ],
            "subtotal": "7.33",
            "discountAmount": None,
            "taxAmount": None,
            "totalAmount": "7.33",
        },
    }

    out = evaluate_df02_rules(
        reference_local_date=date(2026, 12, 9),
        revision_documents=rev_docs,
        effective_by_type=valid_data,
    )
    by_rule = {f.rule_id: f for f in out.findings}
    assert len(by_rule) == 7
    for rid in ("RN-C01", "RN-C02", "RN-C03", "RN-C04", "RN-C05", "RN-C06", "RN-C07"):
        assert by_rule[rid].outcome == ValidationOutcome.PASS, f"{rid} failed: {by_rule[rid]}"

    # Strict budget cap: 500.01 vs 500.00 -> FAIL (NO 1 cent tolerance!)
    over_budget = copy.deepcopy(valid_data)
    over_budget[DocumentType.DOC_C01]["budgetAmount"] = "7.32"
    out_over = evaluate_df02_rules(
        reference_local_date=date(2026, 12, 10),  # Also expired validUntil=2026-12-09!
        revision_documents=rev_docs,
        effective_by_type=over_budget,
    )
    over_by_rule = {f.rule_id: f for f in out_over.findings}
    assert over_by_rule["RN-C04"].outcome == ValidationOutcome.FAIL
    assert over_by_rule["RN-C02"].outcome == ValidationOutcome.FAIL

    # MONETARY_OVERFLOW guard when multiplying huge quantity * unitPrice
    overflow_data = copy.deepcopy(valid_data)
    overflow_data[DocumentType.DOC_C02]["items"][0]["quantity"] = "999999999999"
    overflow_data[DocumentType.DOC_C02]["items"][0]["unitPrice"] = "999999999999"
    with pytest.raises(MonetaryOverflowError):
        evaluate_df02_rules(
            reference_local_date=date(2026, 12, 9),
            revision_documents=rev_docs,
            effective_by_type=overflow_data,
        )
