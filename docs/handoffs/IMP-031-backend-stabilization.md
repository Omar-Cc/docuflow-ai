# Handoff — Estabilización Final y Aceptación Técnica Backend (`IMP-031` / `IMP-032` alcance backend)

- **Responsable:** `AGY-01` (Backend & Architecture)
- **Fecha:** 2026-12-10 (America/Lima)
- **Rama:** `feat/imp-031-backend-stabilization` (creada desde `origin/main` `b84642b`)
- **Contrato congelado:** `v1.0.0` (`18/18` hashes SHA-256 intactos; `31/31` operaciones OpenAPI registradas)
- **Fronteras respetadas:** cero cambios en `frontend/**`, `compose.yaml`, `automation/n8n/**`, `monitoring/**` ni contratos congelados; sin reinicio/detención de servicios Docker de `AGY-02`; sin llamadas adicionales a Gemini/Resend; sin instalación de UiPath.

---

## 1. Resumen de estabilización realizada

1. **Regresión técnica sobre el árbol integrado definitivo (`b84642b` + fixes):**
   - `python scripts/verify_roadmap.py` (`estático`): **PASS** (58 fragmentos, 35 fichas, Word íntegro).
   - `python scripts/verify_contracts.py` (`estático`): **PASS** (`18/18` artefactos `v1.0.0`).
   - `python scripts/check_secrets_guard.py --tracked` (`estático`): **PASS** (`0` secretos).
   - `uv run ruff check .` y `uv run ruff format --check .` (`estático`): **PASS** (`0` errores).
   - `uv run pytest -v` (`real` SQLite/Alembic/FastAPI/TCP loopback + `mock` puerto IA y transporte n8n): **130/130 PASS** (`123` existentes + `6` seguridad/recuperación/backup-restore + `1` contrato RPA HTTP sobre TCP loopback real), incluyendo paridad `31/31` OpenAPI y `0` drift Alembic.
   - Evidencias reutilizadas vigentes: `10/10` pruebas reales Gemini (`docs/evidence/IMP-014/gemini-real-schemas.md`) y `54/54` Vitest (`docs/handoffs/IMP-018-030-accelerated-frontend.md`).
2. **Defectos concretos corregidos (`DEF-01`, `DEF-02`, `DEF-03`):**
   - **`DEF-01` (`backend/app/modules/rpa/service.py`):** persistencia efectiva en `audit_logs` de callbacks RPA rechazados (`409`/`422`) evitando rollback de la fila de auditoría al lanzar excepción.
   - **`DEF-02` (`backend/app/modules/notifications/service.py`):** persistencia efectiva en `audit_logs` de callbacks n8n rechazados (`409`) evitando rollback de la fila de auditoría.
   - **`DEF-03` (`backend/app/modules/rpa/service.py`, `backend/app/modules/ai/worker.py`):** captura de `version` previa antes de actualizaciones CAS sincronizadas por SQLAlchemy 2, corrigiendo el desfase `+1` en `RpaJob.version` devuelto por `/rpa/jobs/{id}/result` (que causaba `412` en `/retry`) y eliminando saltos/colisiones en `workflow_events.aggregate_version`.
3. **Evidencias de seguridad, recuperación, backup/restore y RPA HTTP independiente:**
   - Detalle completo en [backend-security-recovery-and-rpa-http.md](../evidence/IMP-031/backend-security-recovery-and-rpa-http.md).
4. **Reconciliación documental del roadmap:**
   - Actualizado [implementation-status.md](../roadmap/implementation-status.md) diferenciando **implementado**, **integrado**, **verificado** y **pendiente de integración externa**, manteniendo `GATE-03`–`GATE-08` sin declaración prematura de `PASS`.

---

## 2. Instrucciones operativas backend para la demostración

### Arranque local reproducible (sin Docker o diagnóstico puntual)
```powershell
cd backend
uv sync --frozen
uv run alembic upgrade head
uv run python -m app.modules.identity.seed
uv run uvicorn app.main:get_asgi_app --factory --host 127.0.0.1 --port 8000
```

### Variables obligatorias de runtime backend (inyectadas únicamente desde `.env` local privado)
- `APP_ENV=local` (habilita worker IA y dispatcher outbox en `lifespan`; usar `test` solo en Pytest).
- `APP_TIMEZONE=America/Lima`, `DATABASE_PATH`, `DOCUMENT_STORAGE_PATH`, `API_ALLOWED_ORIGINS`.
- `JWT_SECRET_KEY` (>= 32 bytes HS256), `JWT_EXPIRE_MINUTES=15`.
- `GEMINI_API_KEY` (consumida solo en memoria por `GeminiDocumentAiAdapter`), `GEMINI_MODEL=gemini-3.1-flash-lite`.
- `UIPATH_API_TOKEN`, `N8N_WEBHOOK_URL`, `N8N_WEBHOOK_TOKEN`, `N8N_API_TOKEN` (tres credenciales estrictamente distintas).
- **Prohibido:** declarar o inyectar `RESEND_API_KEY` en backend o frontend (exclusiva del contenedor `n8n`, ADR D16).

### Verificaciones rápidas previas a la demo
1. `GET http://127.0.0.1:8000/health` → `200 OK` (confirma SQLite + `PRAGMA foreign_keys=ON`).
2. `GET http://127.0.0.1:8000/metrics` (desde loopback o red `docuflow_monitoring`) → `200 OK` con gauges reconciliados en vivo.
3. Backup seguro previo a demo (SQLite + blobs en directorio fuera de Git): usar `sqlite3.Connection.backup()` (o copia en frío con contenedor detenido) junto con copia íntegra de `DOCUMENT_STORAGE_PATH`.

---

## 3. Pendientes reales fuera del alcance backend

- **AGY-02:** integración viva FE↔BE en navegador (`IMP-018`, `IMP-020`, `IMP-026`, `IMP-027` UI, `IMP-028` UI), ejecución real n8n + Resend (`IMP-025`), Prometheus/Grafana en contenedor con series vivas (`IMP-030`) y suite E2E integral (`IMP-032`).
- **Jennifer:** portal legacy independiente (`IMP-021`), UiPath Attended Robot y reconciliación real (`IMP-023`, `OBL-05`), y refinamiento UX/UI final.
- **Cierre de release y academia (`IMP-033`–`IMP-035`):** Trivy/Dependabot, publicación GHCR (`OBL-06`), verificación final de licencias D10, evaluación experimental D11 de 8 indicadores (`IMP-034`) y entrega académica (`IMP-035`, `OBL-07`).
