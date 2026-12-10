# Handoff Bloque A (`IMP-013`–`IMP-017`) — Flujo IA, Extracción Gemini y Motor Determinista

**Responsable:** `AGY-01` (Backend & Architecture) · **Fecha:** 2026-12-09 (America/Lima)  
**Rama:** `feat/imp-013-ai-workflow` · **Contrato congelado:** `v1.0.0` (`18/18` SHA-256 intactos)  
**Consumidores desbloqueados:** `AGY-02` (`IMP-018` Centro de revisión documental).

---

## 1. Endpoints implementados (OpenAPI `v1.0.0`)

| Método y Ruta | `operationId` | Auth / Alcance | Cabeceras | Respuesta | Errores |
|---|---|---|---|---|---|
| `POST /api/v1/expedients/{id}/submit` | `submitExpedient` | `HumanBearer` (`SOLICITANTE` propietario) | `If-Match`, `Idempotency-Key` | `202` `SubmitResult` + `ETag` | `401, 403, 404, 409, 412, 422, 428` |
| `POST /api/v1/expedients/{id}/process` | `requestProcessing` | `HumanBearer` (`ADMINISTRADOR`) | `If-Match`, `Idempotency-Key` | `202` `ProcessingResult` + `ETag` | `401, 403, 404, 409, 412, 422, 428` |
| `GET /api/v1/expedients/{id}/processing` | `getExpedientProcessing` (`E03`) | `HumanBearer` (propio / asignado) | Query opcional `revisionId` | `200` `ProcessingView` | `401, 403, 404, 422` |
| `GET /api/v1/expedients/{id}/extractions` | `listExpedientExtractions` (`E04`) | `HumanBearer` (`EVALUADOR`/`ADMIN` asignado; `403` solicitante) | Query `cursor`, `limit`, `revisionId`, `docType` | `200` `ExtractionPage` | `401, 403, 404, 422` |
| `GET /api/v1/expedients/{id}/validations` | `getValidations` | `HumanBearer` (propio / asignado; `RN-R06` filtrado para solicitante) | — | `200` `ValidationSnapshot` + `ETag` | `401, 403, 404` |

## 2. Capacidades y garantías implementadas

- **Presentación y snapshots (`IMP-013`):** `POST /submit` fija `document_revisions` + `revision_documents` (últimas versiones por slot, faltantes admitidos por `RN-005`), transición `BORRADOR`/`OBSERVADO → PRESENTADO` y `processing_jobs` (`QUEUED`) en una sola transacción SQLite con `ETag` (`"vN"`), `Idempotency-Key` (`24 h`) y auditoría `RN-020`.
- **Worker interno durable (`IMP-013` / `A07`):** arranque automático en `lifespan` fuera de `APP_ENV=test`, recuperación de leases expirados al iniciar y en bucle, claim atómico CAS (`PRESENTADO → EN_PROCESAMIENTO_IA`), presupuesto de intento `120 s`, tope por llamada `45 s`, lease `150 s`, hasta `2` reintentos automáticos (`5 s` / `20 s` ±20 % jitter, respeto a `429 Retry-After`), descarte de intentos obsoletos y reencolado manual vía `POST /process` sin duplicar intentos activos.
- **Gemini real (`IMP-014` / `D09` / `A10`):** adaptador `GeminiDocumentAiAdapter` sobre `google-genai` (`gemini-3.1-flash-lite`, `ThinkingLevel.MINIMAL`, Structured Outputs, híbrido digital PDF + multimodal PNG/JPEG/PDF escaneado), Prompt Chaining (clasificación zero-shot `document-classifier.v1` → 5 extractores few-shot versionados) y validación estricta local Pydantic Draft 2020-12.
- **Motor determinista (`IMP-015`–`IMP-017`):** reglas `RN-R01`–`RN-R08` (DF-01, incluye `RN-R06` `WARN` por hash + clave comercial completa + indicio incompleto excluyendo propio expediente y `BORRADOR`) y `RN-C01`–`RN-C07` (DF-02, incluye vigencia `America/Lima`, consolidación de partidas por SKU/nombre+unidad, tope presupuestario estricto sin tolerancia y aritmética Decimal `prec>=50` `ROUND_HALF_UP` con guarda `MONETARY_OVERFLOW`).

## 3. Ejemplos sintéticos de consumo (frontend `IMP-018`)

```http
POST /api/v1/expedients/{id}/submit
Authorization: Bearer <jwt-solicitante>
If-Match: "v4"
Idempotency-Key: 11111111-1111-4111-8111-111111111111
```
Respuesta `202 Accepted` (`ETag: "v5"`):
```json
{"expedientId":"...","revisionId":"...","revisionNo":1,"processingJobId":"...","state":"PRESENTADO","version":5}
```

```http
GET /api/v1/expedients/{id}/processing
Authorization: Bearer <jwt>
```
Respuesta `200 OK`:
```json
{"revisionId":"...","jobId":"...","status":"SUCCEEDED","state":"EN_EVALUACION","version":7,"recoverable":false,"updatedAt":"2026-12-10T04:55:00Z"}
```

## 4. Inicialización local

```powershell
cd backend
uv sync --frozen
uv run alembic upgrade head
uv run uvicorn app.main:get_asgi_app --factory --host 127.0.0.1 --port 8000
```

## 5. Verificación realizada

- **`real` (Gemini API):** `10/10` llamadas reales sobre los 6 esquemas congelados (`docs/evidence/IMP-014/gemini-real-schemas.md`).
- **`mock` (puerto IA sintético) + `real` (SQLite/Alembic/FastAPI):** suite Pytest completa (`119/119 PASS`), Ruff `0` errores, `verify_roadmap.py`, `verify_contracts.py` (`18/18`), `check_secrets_guard.py --tracked`.
- **Pendiente de gate:** `GATE-03` requiere además `IMP-018` (`AGY-02`).
