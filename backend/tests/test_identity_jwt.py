"""Tests for HS256 JWT validation, claims, expiration, live DB lookup, and role changes (D03)."""

import base64
import json
import uuid
from datetime import timedelta

import jwt
import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import HumanRole
from app.core.time import utc_now
from app.db.models import User
from app.db.session import DatabaseManager
from app.main import create_app
from app.modules.identity.dependencies import require_human_roles
from app.modules.identity.jwt_service import (
    JWT_AUDIENCE,
    JWT_ISSUER,
    JWT_TOKEN_USE,
    JwtService,
)
from app.modules.identity.schemas import AuthenticatedHuman
from app.modules.identity.seed import SeedCredentials, seed_initial_users

SYNTHETIC_CREDS = SeedCredentials(
    solicitante_password="Synthetic!Solicitante#2026",  # noqa: S106
    evaluador_password="Synthetic!Evaluador#2026",  # noqa: S106
    administrador_password="Synthetic!Administrador#2026",  # noqa: S106
)


def _seed_db(settings: Settings) -> None:
    manager = DatabaseManager(settings.database_path)
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS)
    finally:
        manager.dispose()


def _login_and_get_token(client: TestClient, login: str, password: str) -> tuple[str, dict]:
    resp = client.post("/api/v1/auth/login", json={"login": login, "password": password})
    assert resp.status_code == 200
    body = resp.json()
    return body["accessToken"], body["actor"]


def test_valid_jwt_claims_hygiene_and_auth_me(test_settings: Settings) -> None:
    _seed_db(test_settings)
    application = create_app(test_settings)
    with TestClient(application) as test_client:
        token1, actor = _login_and_get_token(
            test_client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        token2, _ = _login_and_get_token(
            test_client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        assert token1 != token2  # distinct jti per login

        secret = test_settings.jwt_secret_key.get_secret_value()  # type: ignore[union-attr]
        header = jwt.get_unverified_header(token1)
        payload = jwt.decode(
            token1,
            secret,
            algorithms=["HS256"],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
        )
        assert header["alg"] == "HS256"
        assert set(payload.keys()) == {
            "sub",
            "role",
            "iss",
            "aud",
            "iat",
            "nbf",
            "exp",
            "jti",
            "typ",
        }
        assert payload["sub"] == actor["id"]
        assert payload["role"] == "SOLICITANTE"
        assert payload["typ"] == JWT_TOKEN_USE
        assert payload["exp"] - payload["iat"] == 900
        assert "email" not in payload
        assert "password" not in payload
        assert "password_hash" not in payload

        r_me = test_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token1}"})
        assert r_me.status_code == 200
        assert r_me.json() == actor


@pytest.mark.parametrize(
    "auth_header",
    [
        None,
        "",
        "Basic dXNlcjpwYXNz",
        "Bearer",
        "Bearer ",
        "Bearer a b",
        "Bearer not-a-jwt",
        "Bearer header.only",
        "Bearer invalid.base64.sig",
    ],
)
def test_missing_and_malformed_bearer_tokens_rejected_401(
    test_settings: Settings,
    auth_header: str | None,
) -> None:
    _seed_db(test_settings)
    application = create_app(test_settings)
    headers = {} if auth_header is None else {"Authorization": auth_header}
    with TestClient(application) as test_client:
        resp = test_client.get("/api/v1/auth/me", headers=headers)
        assert resp.status_code == 401
        body = resp.json()
        assert set(body.keys()) == {"code", "message", "correlationId"}
        assert body["code"] == "UNAUTHENTICATED"


def test_expired_wrong_signature_tampered_and_disallowed_alg_tokens_rejected(
    test_settings: Settings,
) -> None:
    _seed_db(test_settings)
    jwt_service = JwtService(test_settings)
    secret = test_settings.jwt_secret_key.get_secret_value()  # type: ignore[union-attr]
    sol_id = "00000000-0000-4000-8000-000000000008"

    # 1. Expired token (controlled issued_at in the past — no sleeping!)
    expired_token = jwt_service.issue_access_token(
        user_id=sol_id,
        role=HumanRole.SOLICITANTE,
        issued_at=utc_now() - timedelta(minutes=20),
        ttl_seconds=900,
    )

    # 2. Wrong signature key
    wrong_key_settings = test_settings.model_copy(
        update={
            "jwt_secret_key": SecretStr("another-completely-different-secret-key-at-least-32-bytes")
        }
    )
    wrong_sig_token = JwtService(wrong_key_settings).issue_access_token(
        user_id=sol_id,
        role=HumanRole.SOLICITANTE,
    )

    # 3. Tampered payload (role escalated in payload without re-signing)
    valid_token = jwt_service.issue_access_token(user_id=sol_id, role=HumanRole.SOLICITANTE)
    h_b64, p_b64, s_b64 = valid_token.split(".")
    padded = p_b64 + "=" * (-len(p_b64) % 4)
    tampered_claims = json.loads(base64.urlsafe_b64decode(padded))
    tampered_claims["role"] = "ADMINISTRADOR"
    tampered_p_b64 = (
        base64.urlsafe_b64encode(json.dumps(tampered_claims).encode("utf-8"))
        .rstrip(b"=")
        .decode("ascii")
    )
    tampered_token = f"{h_b64}.{tampered_p_b64}.{s_b64}"

    # 4. Algorithm "none" attack
    none_header = (
        base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode("utf-8"))
        .rstrip(b"=")
        .decode("ascii")
    )
    alg_none_token = f"{none_header}.{p_b64}."

    # 5. Disallowed HMAC algorithm HS512 signed with the SAME secret
    now_ts = int(utc_now().timestamp())
    base_claims = {
        "sub": sol_id,
        "role": "SOLICITANTE",
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": now_ts,
        "nbf": now_ts,
        "exp": now_ts + 900,
        "jti": str(uuid.uuid4()),
        "typ": JWT_TOKEN_USE,
    }
    hs512_token = jwt.encode(base_claims, secret, algorithm="HS512")

    # 6. Invalid claims (wrong iss, wrong aud, wrong typ, non-UUID sub, missing jti, future nbf)
    bad_claim_tokens = [
        jwt.encode({**base_claims, "iss": "evil-issuer"}, secret, algorithm="HS256"),
        jwt.encode({**base_claims, "aud": "wrong-audience"}, secret, algorithm="HS256"),
        jwt.encode({**base_claims, "typ": "refresh_token"}, secret, algorithm="HS256"),
        jwt.encode({**base_claims, "sub": "not-a-uuid"}, secret, algorithm="HS256"),
        jwt.encode({**base_claims, "role": "SUPERADMIN"}, secret, algorithm="HS256"),
        jwt.encode({k: v for k, v in base_claims.items() if k != "jti"}, secret, algorithm="HS256"),
        jwt.encode({**base_claims, "nbf": now_ts + 300}, secret, algorithm="HS256"),
        jwt.encode({**base_claims, "sub": str(uuid.uuid4())}, secret, algorithm="HS256"),
    ]

    application = create_app(test_settings)
    with TestClient(application) as test_client:
        for bad_token in [
            expired_token,
            wrong_sig_token,
            tampered_token,
            alg_none_token,
            hs512_token,
            *bad_claim_tokens,
        ]:
            resp = test_client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {bad_token}"},
            )
            assert resp.status_code == 401
            assert resp.json()["code"] == "UNAUTHENTICATED"


def test_user_deactivation_and_role_change_take_effect_immediately_on_next_request(
    test_settings: Settings,
) -> None:
    _seed_db(test_settings)
    application = create_app(test_settings)

    # Isolated test-only admin probe route (never mounted in production app)
    probe_router = APIRouter()

    @probe_router.get("/_test/admin-only")
    def _admin_only(
        actor: AuthenticatedHuman = Depends(require_human_roles(HumanRole.ADMINISTRADOR)),  # noqa: B008
    ) -> dict[str, str]:
        return {"userId": actor.id, "role": actor.role.value}

    application.include_router(probe_router)

    with TestClient(application) as test_client:
        admin_token, _ = _login_and_get_token(
            test_client,
            "administrador.sintetico",
            SYNTHETIC_CREDS.administrador_password,
        )
        # Initially works as ADMINISTRADOR
        r_ok = test_client.get(
            "/_test/admin-only",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r_ok.status_code == 200
        assert r_ok.json()["role"] == "ADMINISTRADOR"

        # 1. Demote role in DB while JWT still carries `"role": "ADMINISTRADOR"`
        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.transaction_scope() as session:
                admin = session.scalar(
                    select(User).where(User.login_normalized == "administrador.sintetico")
                )
                assert admin is not None
                admin.role = HumanRole.SOLICITANTE.value
                admin.version += 1
        finally:
            manager.dispose()

        # /me immediately reflects live DB role (SOLICITANTE), NOT JWT claim
        r_me_demoted = test_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r_me_demoted.status_code == 200
        assert r_me_demoted.json()["role"] == "SOLICITANTE"

        # Admin-only endpoint immediately denies with 403 FORBIDDEN
        r_denied = test_client.get(
            "/_test/admin-only",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r_denied.status_code == 403
        assert r_denied.json()["code"] == "FORBIDDEN"

        # 2. Deactivate user in DB while JWT is still unexpired
        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.transaction_scope() as session:
                admin = session.scalar(
                    select(User).where(User.login_normalized == "administrador.sintetico")
                )
                assert admin is not None
                admin.is_active = 0
                admin.version += 1
        finally:
            manager.dispose()

        r_inactive = test_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r_inactive.status_code == 401
        assert r_inactive.json()["code"] == "UNAUTHENTICATED"
