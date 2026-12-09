# Backend — DocuFlow AI (`AGY-01 — Backend & Architecture`)

- **Estado:** Estructura base preparada en `IMP-004` (sin lógica de negocio ni lockfile verificado todavía).
- **Unidad de inicialización:** `IMP-005 — Fundamentos FastAPI, persistencia y auditoría`.
- **Contratos obligatorios:** [manifest-v1.0.0.json](../docs/contracts/manifest-v1.0.0.json), [openapi.yaml](../docs/contracts/openapi.yaml), [data-model.md](../docs/domain/data-model.md) (22 tablas), [state-machine.md](../docs/domain/state-machine.md), [business-rules.md](../docs/domain/business-rules.md), [authorization-matrix.md](../docs/domain/authorization-matrix.md).
- **Stack autorizado (D15 / D08 / D09 / D10):** Python 3.12+, FastAPI, Uvicorn (1 proceso + ejecutor secuencial), Pydantic y Pydantic Settings, SQLAlchemy, Alembic, SQLite (`PRAGMA foreign_keys=ON`, diario tradicional inicial), HTTPX, PyJWT, `argon2-cffi`, `google-genai`, Pillow, PyMuPDF (obligaciones AGPL v3 en [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)), `prometheus-client`, Pytest, Ruff.
- **Estrategia de lockfile:** `uv.lock` reproducible generado y verificado en `IMP-005` junto con la auditoría del wheel de PyMuPDF para `GATE-01`.
- **Reglas clave:**
  - `GET /health` y `GET /metrics` fuera de `/api/v1`.
  - Nunca recibir ni inyectar `RESEND_API_KEY` ni credenciales GitHub/GHCR en el runtime del backend.
  - Operaciones de red (Gemini, webhook n8n) siempre fuera de transacciones SQLite.
  - Guardar importes finales en céntimos `INTEGER` firmado de 64 bits con cálculo intermedio `Decimal` (`prec >= 50`, `ROUND_HALF_UP`) y guarda `MONETARY_OVERFLOW`.
