"""Tests for RBAC, ownership, assignment, non-disclosure, technical identities, and log hygiene."""

import logging
import uuid

import pytest
from fastapi import APIRouter, Depends, Request
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import HumanRole
from app.core.errors import ForbiddenError
from app.core.logging import JsonStructuredFormatter
from app.core.time import format_utc_iso
from app.db.models import AuditLog, Document, Expedient, ProcedureRequirement, ProcedureType, User
from app.db.session import DatabaseManager
from app.main import create_app
from app.modules.identity.dependencies import (
    authorize_document_or_raise,
    authorize_expedient_or_raise,
    get_current_human,
    get_db_manager,
    get_n8n_principal,
    get_uipath_principal,
    require_human_roles,
)
from app.modules.identity.passwords import ARGON2ID_PREFIX, PasswordService
from app.modules.identity.policies import (
    EXPEDIENT_CREATE_ROLES,
    ExpedientAction,
    authorize_expedient_access,
    build_expedient_visibility_filter,
    is_eligible_evaluator,
)
from app.modules.identity.repository import UserRepository
from app.modules.identity.schemas import AuthenticatedHuman, TechnicalPrincipal
from app.modules.identity.seed import SeedCredentials, seed_initial_users
from app.modules.identity.technical import build_n8n_webhook_auth_headers

SYNTHETIC_CREDS = SeedCredentials(
    solicitante_password="Synthetic!Solicitante#2026",  # noqa: S106
    evaluador_password="Synthetic!Evaluador#2026",  # noqa: S106
    administrador_password="Synthetic!Administrador#2026",  # noqa: S106
)

SOL_1_ID = "00000000-0000-4000-8000-000000000008"
EVAL_1_ID = "00000000-0000-4000-8000-000000000009"
ADMIN_1_ID = "00000000-0000-4000-8000-000000000010"
SOL_2_ID = "00000000-0000-4000-8000-000000000018"
EVAL_2_ID = "00000000-0000-4000-8000-000000000019"

EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1 = "00000000-0000-4000-8000-000000000101"
EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2 = "00000000-0000-4000-8000-000000000102"
EXP_OWNED_BY_SOL1_UNASSIGNED = "00000000-0000-4000-8000-000000000103"
EXP_OWNED_BY_SOL2_ASSIGNED_ADMIN = "00000000-0000-4000-8000-000000000104"
DOC_FOR_EXP_101 = "00000000-0000-4000-8000-000000000201"
DOC_FOR_EXP_102 = "00000000-0000-4000-8000-000000000202"


def _seed_authz_fixture_world(settings: Settings) -> None:
    """Create isolated synthetic users, expedients, and documents for authorization tests ONLY."""
    manager = DatabaseManager(settings.database_path)
    pw_service = PasswordService()
    now = format_utc_iso()
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS, password_service=pw_service)
        with manager.transaction_scope() as session:
            UserRepository.create_user(
                session,
                user_id=SOL_2_ID,
                login="solicitante2.sintetico",
                password_hash=pw_service.hash_password("Synthetic!Solicitante2#2026"),
                display_name="Solicitante Dos Sintético",
                email="solicitante2@example.test",
                role=HumanRole.SOLICITANTE,
            )
            UserRepository.create_user(
                session,
                user_id=EVAL_2_ID,
                login="evaluador2.sintetico",
                password_hash=pw_service.hash_password("Synthetic!Evaluador2#2026"),
                display_name="Evaluador Dos Sintético",
                email="evaluador2@example.test",
                role=HumanRole.EVALUADOR,
            )
            session.add(
                ProcedureType(
                    code="DF-01",
                    name="Reembolso sintético",
                    active=1,
                    default_evaluator_id=EVAL_1_ID,
                )
            )
            session.flush()
            session.add(
                ProcedureRequirement(procedure_code="DF-01", doc_type="DOC-R01", required=1)
            )
            session.flush()

            session.add_all(
                [
                    Expedient(
                        id=EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1,
                        code="EXP-SINT-0101",
                        procedure_code="DF-01",
                        owner_id=SOL_1_ID,
                        assignee_id=EVAL_1_ID,
                        state="EN_EVALUACION",
                        version=1,
                        effective_input_seq=0,
                        created_at=now,
                        updated_at=now,
                    ),
                    Expedient(
                        id=EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2,
                        code="EXP-SINT-0102",
                        procedure_code="DF-01",
                        owner_id=SOL_2_ID,
                        assignee_id=EVAL_2_ID,
                        state="EN_EVALUACION",
                        version=1,
                        effective_input_seq=0,
                        created_at=now,
                        updated_at=now,
                    ),
                    Expedient(
                        id=EXP_OWNED_BY_SOL1_UNASSIGNED,
                        code="EXP-SINT-0103",
                        procedure_code="DF-01",
                        owner_id=SOL_1_ID,
                        assignee_id=None,
                        state="BORRADOR",
                        version=1,
                        effective_input_seq=0,
                        created_at=now,
                        updated_at=now,
                    ),
                    Expedient(
                        id=EXP_OWNED_BY_SOL2_ASSIGNED_ADMIN,
                        code="EXP-SINT-0104",
                        procedure_code="DF-01",
                        owner_id=SOL_2_ID,
                        assignee_id=ADMIN_1_ID,
                        state="EN_EVALUACION",
                        version=1,
                        effective_input_seq=0,
                        created_at=now,
                        updated_at=now,
                    ),
                ]
            )
            session.flush()

            session.add_all(
                [
                    Document(
                        id=DOC_FOR_EXP_101,
                        expedient_id=EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1,
                        procedure_code="DF-01",
                        doc_type="DOC-R01",
                        version_no=1,
                        storage_key="synthetic/exp101/r01_v1.pdf",
                        original_name="solicitud_101.pdf",
                        sha256="a" * 64,
                        media_type="application/pdf",
                        size_bytes=1024,
                        pages=1,
                        uploaded_by=SOL_1_ID,
                        uploaded_at=now,
                    ),
                    Document(
                        id=DOC_FOR_EXP_102,
                        expedient_id=EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2,
                        procedure_code="DF-01",
                        doc_type="DOC-R01",
                        version_no=1,
                        storage_key="synthetic/exp102/r01_v1.pdf",
                        original_name="solicitud_102.pdf",
                        sha256="b" * 64,
                        media_type="application/pdf",
                        size_bytes=1024,
                        pages=1,
                        uploaded_by=SOL_2_ID,
                        uploaded_at=now,
                    ),
                ]
            )
    finally:
        manager.dispose()


def _build_probe_app(settings: Settings):
    """Attach isolated test-only probe routes to verify real DocuIdentity dependencies."""
    application = create_app(settings)
    probe = APIRouter(prefix="/_test")

    @probe.post("/expedients/create")
    def _probe_create(
        actor: AuthenticatedHuman = Depends(require_human_roles(*EXPEDIENT_CREATE_ROLES)),  # noqa: B008
    ) -> dict[str, str]:
        return {"ownerId": actor.id}

    @probe.get("/expedients/{expedient_id}")
    def _probe_view(
        expedient_id: str,
        request: Request,
        actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
        db_manager: DatabaseManager = Depends(get_db_manager),  # noqa: B008
    ) -> dict[str, str]:
        with db_manager.read_session() as session:
            expedient = session.get(Expedient, expedient_id)
        authorize_expedient_or_raise(
            db_manager=db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.VIEW_DETAIL,
            request_path=request.url.path,
            requested_resource_id=expedient_id,
        )
        assert expedient is not None
        return {"id": expedient.id, "code": expedient.code}

    @probe.post("/expedients/{expedient_id}/review")
    def _probe_review(
        expedient_id: str,
        request: Request,
        actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
        db_manager: DatabaseManager = Depends(get_db_manager),  # noqa: B008
    ) -> dict[str, str]:
        with db_manager.read_session() as session:
            expedient = session.get(Expedient, expedient_id)
        authorize_expedient_or_raise(
            db_manager=db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.REVIEW_OR_DECIDE,
            request_path=request.url.path,
            requested_resource_id=expedient_id,
        )
        assert expedient is not None
        return {"reviewed": expedient.id}

    @probe.post("/expedients/{expedient_id}/assign")
    def _probe_assign(
        expedient_id: str,
        request: Request,
        actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
        db_manager: DatabaseManager = Depends(get_db_manager),  # noqa: B008
    ) -> dict[str, str]:
        with db_manager.read_session() as session:
            expedient = session.get(Expedient, expedient_id)
        authorize_expedient_or_raise(
            db_manager=db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.ASSIGN_OR_REASSIGN,
            request_path=request.url.path,
            requested_resource_id=expedient_id,
        )
        assert expedient is not None
        return {"assignedTarget": expedient.id}

    @probe.post("/expedients/{expedient_id}/retry-rpa")
    def _probe_retry_rpa(
        expedient_id: str,
        request: Request,
        actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
        db_manager: DatabaseManager = Depends(get_db_manager),  # noqa: B008
    ) -> dict[str, str]:
        with db_manager.read_session() as session:
            expedient = session.get(Expedient, expedient_id)
        authorize_expedient_or_raise(
            db_manager=db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.MANAGE_RPA,
            request_path=request.url.path,
            requested_resource_id=expedient_id,
        )
        assert expedient is not None
        return {"retried": expedient.id}

    @probe.get("/expedients/{expedient_id}/documents/{document_id}")
    def _probe_document(
        expedient_id: str,
        document_id: str,
        request: Request,
        actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
        db_manager: DatabaseManager = Depends(get_db_manager),  # noqa: B008
    ) -> dict[str, str]:
        with db_manager.read_session() as session:
            expedient = session.get(Expedient, expedient_id)
            document = session.get(Document, document_id)
        authorize_document_or_raise(
            db_manager=db_manager,
            actor=actor,
            expedient=expedient,
            document=document,
            request_path=request.url.path,
            requested_document_id=document_id,
        )
        assert document is not None
        return {"documentId": document.id}

    @probe.post("/rpa/claim")
    def _probe_uipath(
        principal: TechnicalPrincipal = Depends(get_uipath_principal),  # noqa: B008
    ) -> dict[str, str]:
        return {"principal": principal.principal_id, "kind": principal.kind.value}

    @probe.post("/notifications/result")
    def _probe_n8n(
        principal: TechnicalPrincipal = Depends(get_n8n_principal),  # noqa: B008
    ) -> dict[str, str]:
        return {"principal": principal.principal_id, "kind": principal.kind.value}

    application.include_router(probe)
    return application


def _token(client: TestClient, login: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"login": login, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["accessToken"])


def test_rbac_ownership_assignment_and_non_disclosure_matrix(test_settings: Settings) -> None:
    _seed_authz_fixture_world(test_settings)
    application = _build_probe_app(test_settings)

    with TestClient(application) as client:
        sol_tok = _token(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_tok = _token(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        admin_tok = _token(
            client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
        )
        h_sol = {"Authorization": f"Bearer {sol_tok}"}
        h_eval = {"Authorization": f"Bearer {eval_tok}"}
        h_admin = {"Authorization": f"Bearer {admin_tok}"}

        # 1. SOLICITANTE: own resource allowed, foreign or nonexistent resource -> uniform 404
        assert client.post("/_test/expedients/create", headers=h_sol).status_code == 200
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}", headers=h_sol
            ).status_code
            == 200
        )
        r_foreign = client.get(
            f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2}", headers=h_sol
        )
        r_guessed = client.get(f"/_test/expedients/{uuid.uuid4()}", headers=h_sol)
        assert r_foreign.status_code == 404
        assert r_guessed.status_code == 404
        assert r_foreign.json()["code"] == r_guessed.json()["code"] == "NOT_FOUND"
        assert r_foreign.json()["message"] == r_guessed.json()["message"]

        # Document access: own doc allowed, foreign/mismatched doc -> uniform 404
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/documents/{DOC_FOR_EXP_101}",
                headers=h_sol,
            ).status_code
            == 200
        )
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/documents/{DOC_FOR_EXP_102}",
                headers=h_sol,
            ).status_code
            == 404
        )
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2}/documents/{DOC_FOR_EXP_102}",
                headers=h_sol,
            ).status_code
            == 404
        )

        # SOLICITANTE lacks capability for review, assign, RPA retry -> 403 FORBIDDEN
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/review", headers=h_sol
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/assign", headers=h_sol
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/retry-rpa", headers=h_sol
            ).status_code
            == 403
        )

        # 2. EVALUADOR: assigned expedient allowed; unassigned or other evaluator's -> 404
        assert client.post("/_test/expedients/create", headers=h_eval).status_code == 403
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}", headers=h_eval
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/review", headers=h_eval
            ).status_code
            == 200
        )
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2}", headers=h_eval
            ).status_code
            == 404
        )
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_UNASSIGNED}", headers=h_eval
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2}/review", headers=h_eval
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/retry-rpa", headers=h_eval
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/assign", headers=h_eval
            ).status_code
            == 403
        )

        # Deassigning evaluator immediately revokes detail & review access (404)
        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.transaction_scope() as session:
                exp = session.get(Expedient, EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1)
                assert exp is not None
                exp.assignee_id = EVAL_2_ID
        finally:
            manager.dispose()

        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}", headers=h_eval
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/review", headers=h_eval
            ).status_code
            == 404
        )

        # 3. ADMINISTRADOR: administrative ops allowed globally, detail/review ONLY when assigned!
        assert client.post("/_test/expedients/create", headers=h_admin).status_code == 403
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_UNASSIGNED}/assign", headers=h_admin
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}/retry-rpa", headers=h_admin
            ).status_code
            == 200
        )
        # Admin does NOT have detail/content/review access to an unassigned/foreign expedient (404)
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL1_UNASSIGNED}", headers=h_admin
            ).status_code
            == 404
        )
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2}/documents/{DOC_FOR_EXP_102}",
                headers=h_admin,
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2}/review", headers=h_admin
            ).status_code
            == 404
        )
        # Admin CAN view and review expedient assigned to admin
        assert (
            client.get(
                f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_ADMIN}", headers=h_admin
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_ADMIN}/review", headers=h_admin
            ).status_code
            == 200
        )


def test_query_visibility_filters_and_evaluator_eligibility(test_settings: Settings) -> None:
    _seed_authz_fixture_world(test_settings)
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            sol_user = session.get(User, SOL_1_ID)
            eval_user = session.get(User, EVAL_1_ID)
            admin_user = session.get(User, ADMIN_1_ID)
            assert sol_user is not None and eval_user is not None and admin_user is not None

            assert is_eligible_evaluator(sol_user) is False
            assert is_eligible_evaluator(eval_user) is True
            assert is_eligible_evaluator(admin_user) is True

            # Inactive evaluator/admin is NOT eligible for assignment (D04)
            inactive_eval = AuthenticatedHuman(
                id=EVAL_1_ID,
                login_normalized=eval_user.login_normalized,
                display_name=eval_user.display_name,
                email=eval_user.email,
                role=HumanRole.EVALUADOR,
                is_active=False,
                version=1,
            )
            assert is_eligible_evaluator(inactive_eval) is False

            # Verify MUTATE_AS_OWNER and TRIGGER_AI_PROCESS policies explicitly
            exp_101 = session.get(Expedient, EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1)
            exp_102 = session.get(Expedient, EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2)
            assert exp_101 is not None and exp_102 is not None

            sol_actor = AuthenticatedHuman(
                id=SOL_1_ID,
                login_normalized=sol_user.login_normalized,
                display_name=sol_user.display_name,
                email=sol_user.email,
                role=HumanRole.SOLICITANTE,
                is_active=True,
                version=1,
            )
            eval_actor = AuthenticatedHuman(
                id=EVAL_1_ID,
                login_normalized=eval_user.login_normalized,
                display_name=eval_user.display_name,
                email=eval_user.email,
                role=HumanRole.EVALUADOR,
                is_active=True,
                version=1,
            )
            admin_actor = AuthenticatedHuman(
                id=ADMIN_1_ID,
                login_normalized=admin_user.login_normalized,
                display_name=admin_user.display_name,
                email=admin_user.email,
                role=HumanRole.ADMINISTRADOR,
                is_active=True,
                version=1,
            )

            sol_ids = {
                row.id
                for row in session.scalars(
                    select(Expedient).where(build_expedient_visibility_filter(sol_actor))
                ).all()
            }
            assert sol_ids == {EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1, EXP_OWNED_BY_SOL1_UNASSIGNED}

            eval_ids = {
                row.id
                for row in session.scalars(
                    select(Expedient).where(build_expedient_visibility_filter(eval_actor))
                ).all()
            }
            assert eval_ids == {EXP_OWNED_BY_SOL1_ASSIGNED_EVAL1}

            admin_ordinary_ids = {
                row.id
                for row in session.scalars(
                    select(Expedient).where(build_expedient_visibility_filter(admin_actor))
                ).all()
            }
            assert admin_ordinary_ids == {EXP_OWNED_BY_SOL2_ASSIGNED_ADMIN}

            admin_unassigned_ids = {
                row.id
                for row in session.scalars(
                    select(Expedient).where(
                        build_expedient_visibility_filter(admin_actor, unassigned_only=True)
                    )
                ).all()
            }
            assert admin_unassigned_ids == {EXP_OWNED_BY_SOL1_UNASSIGNED}

            with pytest.raises(ForbiddenError):
                build_expedient_visibility_filter(sol_actor, unassigned_only=True)
            with pytest.raises(ForbiddenError):
                build_expedient_visibility_filter(eval_actor, unassigned_only=True)

            # Policy matrix checks for owner mutation and admin AI trigger
            assert authorize_expedient_access(
                sol_actor, exp_101, ExpedientAction.MUTATE_AS_OWNER
            ).allowed
            assert (
                authorize_expedient_access(
                    sol_actor, exp_102, ExpedientAction.MUTATE_AS_OWNER
                ).http_status
                == 404
            )
            assert (
                authorize_expedient_access(
                    eval_actor, exp_101, ExpedientAction.MUTATE_AS_OWNER
                ).http_status
                == 403
            )
            assert (
                authorize_expedient_access(
                    admin_actor, exp_101, ExpedientAction.MUTATE_AS_OWNER
                ).http_status
                == 403
            )
            assert authorize_expedient_access(
                admin_actor, exp_101, ExpedientAction.TRIGGER_AI_PROCESS
            ).allowed
            assert (
                authorize_expedient_access(
                    sol_actor, exp_101, ExpedientAction.TRIGGER_AI_PROCESS
                ).http_status
                == 403
            )
            assert (
                authorize_expedient_access(
                    eval_actor, exp_101, ExpedientAction.TRIGGER_AI_PROCESS
                ).http_status
                == 403
            )
    finally:
        manager.dispose()


def test_technical_identities_strict_isolation_and_cross_rejection(
    test_settings: Settings,
) -> None:
    _seed_authz_fixture_world(test_settings)
    application = _build_probe_app(test_settings)

    uipath_tok = test_settings.uipath_api_token.get_secret_value()  # type: ignore[union-attr]
    n8n_api_tok = test_settings.n8n_api_token.get_secret_value()  # type: ignore[union-attr]
    n8n_webhook_tok = test_settings.n8n_webhook_token.get_secret_value()  # type: ignore[union-attr]

    with TestClient(application) as client:
        human_jwt = _token(
            client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
        )

        # Valid technical credentials succeed on their exact scheme
        r_uipath_ok = client.post(
            "/_test/rpa/claim", headers={"Authorization": f"Bearer {uipath_tok}"}
        )
        assert r_uipath_ok.status_code == 200
        assert r_uipath_ok.json() == {"principal": "uipath-attended", "kind": "UiPathBearer"}

        r_n8n_ok = client.post(
            "/_test/notifications/result", headers={"Authorization": f"Bearer {n8n_api_tok}"}
        )
        assert r_n8n_ok.status_code == 200
        assert r_n8n_ok.json() == {"principal": "n8n-notifications", "kind": "N8nBearer"}

        # Missing or wrong/random token -> 401 UNAUTHENTICATED
        for path in ("/_test/rpa/claim", "/_test/notifications/result"):
            assert client.post(path).status_code == 401
            assert (
                client.post(
                    path, headers={"Authorization": "Bearer wrong-random-token"}
                ).status_code
                == 401
            )

        # Cross-identity misuse -> 403 FORBIDDEN (never interchangeable!)
        assert (
            client.post(
                "/_test/rpa/claim", headers={"Authorization": f"Bearer {n8n_api_tok}"}
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/_test/rpa/claim", headers={"Authorization": f"Bearer {n8n_webhook_tok}"}
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/_test/rpa/claim", headers={"Authorization": f"Bearer {human_jwt}"}
            ).status_code
            == 403
        )

        assert (
            client.post(
                "/_test/notifications/result", headers={"Authorization": f"Bearer {uipath_tok}"}
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/_test/notifications/result",
                headers={"Authorization": f"Bearer {n8n_webhook_tok}"},
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/_test/notifications/result", headers={"Authorization": f"Bearer {human_jwt}"}
            ).status_code
            == 403
        )

        # Technical tokens CANNOT authenticate on HumanBearer routes (/api/v1/auth/me) -> 403
        for tech_token in (uipath_tok, n8n_api_tok, n8n_webhook_tok):
            r_human_reject = client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {tech_token}"},
            )
            assert r_human_reject.status_code == 403
            assert r_human_reject.json()["code"] == "FORBIDDEN"

    # Outbound webhook header helper binds exclusively to N8N_WEBHOOK_TOKEN
    outbound_headers = build_n8n_webhook_auth_headers(test_settings)
    assert outbound_headers == {"Authorization": f"Bearer {n8n_webhook_tok}"}
    with pytest.raises(RuntimeError):
        build_n8n_webhook_auth_headers(test_settings.model_copy(update={"n8n_webhook_token": None}))


def test_zero_secrets_jwts_or_hashes_in_logs_and_audit_entries(
    test_settings: Settings,
) -> None:
    _seed_authz_fixture_world(test_settings)
    application = _build_probe_app(test_settings)

    captured_logs: list[str] = []

    class _ListHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            captured_logs.append(self.format(record))

    docuflow_logger = logging.getLogger("docuflow")
    handler = _ListHandler()
    handler.setFormatter(JsonStructuredFormatter())
    docuflow_logger.addHandler(handler)

    uipath_tok = test_settings.uipath_api_token.get_secret_value()  # type: ignore[union-attr]
    n8n_api_tok = test_settings.n8n_api_token.get_secret_value()  # type: ignore[union-attr]
    n8n_webhook_tok = test_settings.n8n_webhook_token.get_secret_value()  # type: ignore[union-attr]
    jwt_secret = test_settings.jwt_secret_key.get_secret_value()  # type: ignore[union-attr]

    try:
        with TestClient(application) as client:
            corr = str(uuid.uuid4())
            r_login = client.post(
                "/api/v1/auth/login",
                json={
                    "login": "solicitante.sintetico",
                    "password": SYNTHETIC_CREDS.solicitante_password,
                },
                headers={"X-Correlation-Id": corr},
            )
            assert r_login.status_code == 200
            jwt_token = r_login.json()["accessToken"]

            # Trigger multiple security events (valid /me, bad login, 404 non-disclosure, 403 tech)
            assert (
                client.get(
                    "/api/v1/auth/me", headers={"Authorization": f"Bearer {jwt_token}"}
                ).status_code
                == 200
            )
            assert (
                client.post(
                    "/api/v1/auth/login",
                    json={"login": "solicitante.sintetico", "password": "BadPassword#LeakCheck"},
                ).status_code
                == 401
            )
            assert (
                client.get(
                    f"/_test/expedients/{EXP_OWNED_BY_SOL2_ASSIGNED_EVAL2}",
                    headers={"Authorization": f"Bearer {jwt_token}"},
                ).status_code
                == 404
            )
            assert (
                client.post(
                    "/_test/rpa/claim",
                    headers={"Authorization": f"Bearer {n8n_api_tok}"},
                ).status_code
                == 403
            )
            assert (
                client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {uipath_tok}"},
                ).status_code
                == 403
            )
    finally:
        docuflow_logger.removeHandler(handler)

    all_logs_blob = "\n".join(captured_logs)
    assert len(captured_logs) >= 5

    sensitive_values = [
        SYNTHETIC_CREDS.solicitante_password,
        "BadPassword#LeakCheck",
        ARGON2ID_PREFIX,
        jwt_token,
        jwt_secret,
        uipath_tok,
        n8n_api_tok,
        n8n_webhook_tok,
    ]
    for secret in sensitive_values:
        assert secret not in all_logs_blob

    # Verify persisted audit_logs rows contain correlated entries and ZERO secrets
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            rows = session.scalars(select(AuditLog)).all()
            actions = {row.action for row in rows}
            assert "AUTH_LOGIN_SUCCEEDED" in actions
            assert "AUTH_LOGIN_FAILED" in actions
            assert "AUTHZ_ACCESS_DENIED" in actions
            assert "TECHNICAL_AUTH_FAILED" in actions
            assert "AUTH_TOKEN_REJECTED" in actions

            correlated = [r for r in rows if r.correlation_id == corr]
            assert len(correlated) == 1
            assert correlated[0].action == "AUTH_LOGIN_SUCCEEDED"

            audit_blob = "\n".join(f"{r.action} {r.details} {r.subject_id}" for r in rows)
            for secret in sensitive_values:
                assert secret not in audit_blob
    finally:
        manager.dispose()


def test_formatter_redacts_argon2id_hash_even_in_free_text() -> None:
    pw_hash = PasswordService().hash_password("Synthetic!FormatterRedaction#2026")
    formatter = JsonStructuredFormatter()
    record = logging.LogRecord(
        name="docuflow.identity.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=f"Unexpected leak check {pw_hash}",
        args=(),
        exc_info=None,
    )
    record.note = f"stored={pw_hash}"
    formatted = formatter.format(record)
    assert ARGON2ID_PREFIX not in formatted
    assert pw_hash not in formatted
    assert "[REDACTED]" in formatted


def test_login_rehash_and_audit_rollback_atomically_on_failure(
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_authz_fixture_world(test_settings)
    from app.modules.identity.passwords import Argon2Parameters

    older_hash = PasswordService(
        Argon2Parameters(time_cost=1, memory_cost_kib=16_384, parallelism=1)
    ).hash_password(SYNTHETIC_CREDS.solicitante_password)

    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.transaction_scope() as session:
            sol = session.get(User, SOL_1_ID)
            assert sol is not None
            sol.password_hash = older_hash
    finally:
        manager.dispose()

    def _boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("simulated audit write failure")

    monkeypatch.setattr("app.modules.identity.service.audit_login_succeeded", _boom)

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        res = client.post(
            "/api/v1/auth/login",
            json={
                "login": "solicitante.sintetico",
                "password": SYNTHETIC_CREDS.solicitante_password,
            },
        )
        assert res.status_code == 503
        assert res.json()["code"] == "UNAVAILABLE"

    # Both the password_hash upgrade and audit entry must have rolled back together (RN-020)
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            sol_after = session.get(User, SOL_1_ID)
            assert sol_after is not None
            assert sol_after.password_hash == older_hash
            succeeded_audits = session.scalars(
                select(AuditLog).where(AuditLog.action == "AUTH_LOGIN_SUCCEEDED")
            ).all()
            assert succeeded_audits == []
    finally:
        manager.dispose()
