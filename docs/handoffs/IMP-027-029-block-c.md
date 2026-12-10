# Handoff Bloque C (`IMP-027`, `IMP-028`, `IMP-029`) — Administración, Dashboard y Métricas Prometheus

**Responsable:** `AGY-01` (Backend & Architecture) · **Fecha:** 2026-12-09 (America/Lima)  
**Rama:** `feat/block-c-admin-dashboard-metrics` · **Contrato congelado:** `v1.0.0` (`18/18` SHA-256 intactos · **`31/31` operaciones OpenAPI implementadas**)  
**Consumidores desbloqueados:** `AGY-02` (`IMP-027` UI, `IMP-028` UI, `IMP-030` Prometheus & Grafana, `IMP-032` E2E).

---

## 1. Endpoints implementados en Bloque C (completan `31/31` OpenAPI `v1.0.0`)

| Método y Ruta | `operationId` | Auth / Alcance | Cabeceras / Query | Respuesta |
|---|---|---|---|---|
| `GET /api/v1/users` | `listUsers` (`E07`) | `HumanBearer` (`ADMINISTRADOR`) | `cursor`, `limit`, `role`, `isActive`, `q` | `200` `UserPage` (sin hashes ni contraseñas) |
| `POST /api/v1/users` | `createUser` (`E07`) | `HumanBearer` (`ADMINISTRADOR`) | `Idempotency-Key` | `201` `UserAdminView` + `ETag` |
| `PATCH /api/v1/users/{id}` | `updateUser` (`E07`) | `HumanBearer` (`ADMINISTRADOR`) | `If-Match`, `Idempotency-Key` | `200` `UserAdminView` + `ETag` |
| `PATCH /api/v1/expedients/{id}/assignment` | `assignExpedient` (`E08`) | `HumanBearer` (`ADMINISTRADOR`) | `If-Match`, `Idempotency-Key` | `200` `AssignmentResult` + `ETag` |
| `GET /api/v1/audit` | `listAudit` (`E09`) | `HumanBearer` (`ADMINISTRADOR`) | `cursor`, `limit`, `correlationId`, `action`, `from`, `to` | `200` `AuditPage` (proyección redactada) |
| `GET /api/v1/dashboard/summary` | `getDashboardSummary` | `HumanBearer` (`EVALUADOR` / `ADMINISTRADOR`) | `procedureCode` (`DF-01` \| `DF-02`) | `200` `DashboardSummary` (`GLOBAL` \| `ASSIGNED`) |
| `GET /metrics` | `getMetrics` | Solo red de monitoreo (loopback / RFC 1918; `403` externo) | — | `200` `text/plain` Prometheus |

---

## 2. Catálogo oficial de métricas Prometheus (`GET /metrics` — para `AGY-02` / `IMP-030`)

Todas las etiquetas son de **baja cardinalidad** (cero IDs de expediente, cero correos, cero nombres de archivo ni contenido documental):

| Métrica | Tipo | Etiquetas | Descripción |
|---|---|---|---|
| `docuflow_http_requests_total` | Counter | `method`, `route`, `status_class` | Total de solicitudes HTTP por clase de estado (`2xx`..`5xx`). |
| `docuflow_http_request_duration_seconds` | Histogram | `method`, `route` | Latencia HTTP en segundos. |
| `docuflow_db_transactions_total` | Counter | `outcome` (`committed`, `rolled_back`) | Transacciones SQLite confirmadas/revertidas. |
| `docuflow_audit_events_total` | Counter | `actor_kind`, `outcome` | Eventos de auditoría transaccional `RN-020`. |
| `docuflow_ai_jobs_total` | Counter | `status`, `procedure_code` | Intentos/trabajos IA (`SUCCEEDED`, `STALE_DISCARDED`, `RETRYABLE_ERROR`, `PERMANENT_ERROR`). Alineado con `03-application-ai-automation.json`. |
| `docuflow_ai_processing_duration_seconds` | Histogram | `procedure_code` | Duración de procesamiento IA en segundos. |
| `docuflow_ai_tokens_total` | Counter | `kind` (`prompt`, `output`, `thought`) | Tokens reportados por Gemini cuando están disponibles. |
| `docuflow_validation_results_total` | Counter | `procedure_code`, `rule_id`, `outcome`, `severity` | Hallazgos deterministas evaluados (`RN-R01..R08`, `RN-C01..C07`). |
| `docuflow_rpa_jobs_total` | Counter | `status`, `mode` (`REGISTER`, `RECONCILE`) | Resultados RPA aplicados o expirados. Alineado con `03-application-ai-automation.json`. |
| `docuflow_notifications_total` | Counter | `workflow`, `status` (`ACCEPTED`, `FAILED`, `UNCERTAIN`) | Resultados de callbacks n8n/Resend. Alineado con `03-application-ai-automation.json`. |
| `docuflow_expedients_by_state` | Gauge (SQLite) | `state`, `procedure_code` | Conciliado en vivo contra `expedients` en cada scrape. Alineado con `03-application-ai-automation.json`. |
| `docuflow_processing_jobs_by_status` | Gauge (SQLite) | `status` (`QUEUED..FAILED`) | Conciliado en vivo contra `processing_jobs`. |
| `docuflow_rpa_jobs_by_status` | Gauge (SQLite) | `status` (`PENDING..UNCERTAIN`) | Conciliado en vivo contra `automation_jobs`. |
| `docuflow_notifications_by_status` | Gauge (SQLite) | `workflow`, `status` | Conciliado en vivo contra `notifications`. |
| `docuflow_outbox_by_state` | Gauge (SQLite) | `state` (`READY`, `LEASED`, `DISPATCHED`, `HELD`) | Conciliado en vivo contra `outbox`. |

---

## 3. Verificación realizada

- **`real` (SQLite/Alembic/FastAPI):** `31/31` operaciones OpenAPI `v1.0.0` registradas, suite Pytest de regresión completa verde, `ruff check` + `ruff format --check` `0` errores, `verify_roadmap.py`, `verify_contracts.py` (`18/18`), `check_secrets_guard.py --tracked`.
- **Pendiente de gate:** `GATE-06` requiere además UI `IMP-027`/`IMP-028` y aprovisionamiento real de Prometheus + Grafana (`IMP-030`, `AGY-02`).
