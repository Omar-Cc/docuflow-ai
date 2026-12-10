# Backend — DocuFlow AI (`AGY-01 — Backend & Architecture`)

- **Estado:** Fundamentos (`IMP-005`) y módulo `DocuIdentity` (`IMP-008`, `feat/imp-008-backend-auth`) implementados: FastAPI, Uvicorn, Pydantic Settings, SQLAlchemy 2, Alembic (22 tablas congeladas `v1.0.0`), auditoría transaccional (`RN-020`), aritmética monetaria exacta (`D06`/`A06`), `GET /health`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, Argon2id (`argon2-cffi`), JWT HS256 de 15 min (`PyJWT`), RBAC/ownership (`authorization-matrix.md`), identidades técnicas aisladas (`UiPathBearer`, `N8nBearer`), inicialización idempotente de las tres cuentas ficticias, `uv.lock` verificado y suite Pytest + Ruff.
- **Contratos obligatorios:** [manifest-v1.0.0.json](../docs/contracts/manifest-v1.0.0.json), [openapi.yaml](../docs/contracts/openapi.yaml), [data-model.md](../docs/domain/data-model.md) (22 tablas), [state-machine.md](../docs/domain/state-machine.md), [business-rules.md](../docs/domain/business-rules.md), [authorization-matrix.md](../docs/domain/authorization-matrix.md).
- **Licencia PyMuPDF (D10):** `pymupdf==2.2` fijado en `uv.lock`; textos literales conservados en [licenses/PYMUPDF-COPYING.txt](licenses/PYMUPDF-COPYING.txt) y [licenses/GNU_AFFERO_GPL_3.0.txt](licenses/GNU_AFFERO_GPL_3.0.txt), documentados en [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

## Comandos reproducibles (desde `backend/`)

```powershell
# 1. Instalar entorno aislado desde lockfile
uv sync --locked

# 2. Aplicar migraciones Alembic desde cero y verificar cero drift
uv run alembic upgrade head
uv run alembic check

# 3. Inicializar de forma idempotente las 3 cuentas ficticias (modo interactivo seguro)
uv run python -m app.modules.identity.seed --prompt

# 4. Ejecutar pruebas automatizadas, lint y formato
uv run pytest -v
uv run ruff check .
uv run ruff format --check .

# 5. Levantar servidor local Uvicorn (un proceso, D08)
uv run uvicorn app.main:get_asgi_app --factory --host 127.0.0.1 --port 8000
```

## Reglas clave

- `GET /health` y (en `IMP-029`) `GET /metrics` residen fuera de `/api/v1`.
- Nunca recibir ni inyectar `RESEND_API_KEY` ni credenciales GitHub/GHCR en el runtime del backend.
- SQLite opera con `PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = DELETE` (D08) y transacciones breves sin llamadas de red dentro de la transacción.
- Importes finales PEN en céntimos `INTEGER` firmado de 64 bits con cálculo intermedio `Decimal` (`prec >= 50`, `ROUND_HALF_UP`) y guarda `MONETARY_OVERFLOW`.
