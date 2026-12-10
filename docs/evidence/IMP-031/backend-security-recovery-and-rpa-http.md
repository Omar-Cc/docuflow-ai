# Evidencia de Estabilización Backend, Seguridad, Recuperación y Contrato RPA HTTP (`IMP-031` / `IMP-032` parcial backend)

- **Fecha:** 2026-12-10 (America/Lima)
- **Responsable:** `AGY-01` (Backend & Architecture)
- **Base integrada:** `origin/main` (`b84642b`, tras PR #8 `869a3c1`, PR #9 `6c740b1`, PR #10 `b84642b`)
- **Rama de estabilización:** `feat/imp-031-backend-stabilization`
- **Contrato congelado:** `v1.0.0` (`docs/contracts/manifest-v1.0.0.json`, `18/18` hashes SHA-256 intactos, `31/31` operaciones OpenAPI registradas)
- **Aislamiento garantizado:** todas las pruebas de seguridad, recuperación, backup/restore y HTTP RPA se ejecutaron sobre bases de datos SQLite temporales y almacenamiento temporal (`tmp_path`), sin tocar el entorno Docker ni los datos de demostración gestionados por `AGY-02`, y sin repetir llamadas a Google Gemini ni a Resend.

---

## 1. Defectos concretos detectados y corregidos

| ID | Severidad | Componente | Defecto detectado | Corrección aplicada | Verificación |
|---|---|---|---|---|---|
| **DEF-01** | Alta (Seguridad / Auditoría `RN-020`) | `backend/app/modules/rpa/service.py` (`report_result`) | Los rechazos de callbacks RPA inválidos (`ATTEMPT_MISMATCH_OR_WRONG_PRINCIPAL`, `CONTRADICTORY_OR_SUPERSEDED_ATTEMPT`, `LEASE_EXPIRED_OR_NOT_ACTIVE`) llamaban a `record_audit_event(...)` dentro de `transaction_scope()` y lanzaban `ConflictError()` inmediatamente, haciendo rollback silencioso del registro en `audit_logs`. Adicionalmente `PORTAL_CODE_MISMATCH` y `DUPLICATE_EXTERNAL_CODE` no persistían auditoría de rechazo. | Se difiere el `raise` fuera del bloque `transaction_scope()` cuando no ha habido mutaciones de negocio, confirmando únicamente el registro sanitizado en `audit_logs` (`RPA_RESULT_REJECTED` / `RPA_STALE_RESULT_REJECTED`) antes de devolver HTTP `409`/`422`. | `real` (SQLite/FastAPI): `test_rpa_and_n8n_rejected_callbacks_persist_audit_and_uncertain_handling` + `test_independent_rpa_http_contract_over_real_tcp_loopback` |
| **DEF-02** | Alta (Seguridad / Auditoría `RN-020`) | `backend/app/modules/notifications/service.py` (`report_notification_result`) | Los rechazos de callbacks n8n inválidos (`EVENT_ID_MISMATCH`, `ATTEMPT_NOT_FOUND_OR_MISMATCH`, `ATTEMPT_ALREADY_RESOLVED_DIFFERENTLY`, `STALE_OR_NON_ACTIVE_ATTEMPT`) llamaban a `record_audit_event(...)` dentro de `transaction_scope()` antes de lanzar `ConflictError()`, revirtiendo la fila de `audit_logs`. | Mismo patrón seguro: se confirma el evento sanitizado `NOTIFICATION_CALLBACK_REJECTED` con cero mutaciones de negocio y se lanza `ConflictError()` tras cerrar la transacción. | `real` (SQLite/FastAPI): `test_rpa_and_n8n_rejected_callbacks_persist_audit_and_uncertain_handling` (`3/3` rechazos persistidos en `GET /api/v1/audit`) |
| **DEF-03** | Alta (Concurrencia ETag / Integridad de versiones) | `backend/app/modules/rpa/service.py` (7 sitios) y `backend/app/modules/ai/worker.py` (2 sitios) | Tras ejecutar `RpaRepository.cas_update_job(...)` o `ExpedientRepository.bump_version_cas(...)`, SQLAlchemy 2 sincroniza automáticamente el identity map (`job.version` / `expedient.version` ya incrementados en memoria). El código calculaba luego `new_job_ver = job.version + 1` y `new_exp_ver = expedient.version + 1`, devolviendo `version` desfasada en `+1` en `POST /api/v1/rpa/jobs/{id}/result` (causando `412 Precondition Failed` al usar dicha versión en `If-Match` de `/retry`) y registrando `WorkflowEvent.aggregate_version` con saltos y colisiones en el historial. | Se captura explícitamente `prev_job_ver = job.version` / `prev_exp_ver = expedient.version` antes de cada actualización CAS y se asigna `new_*_ver = prev_*_ver + 1`. | `real` (TCP loopback + SQLite): `test_independent_rpa_http_contract_over_real_tcp_loopback` valida `If-Match` directo tras `/result` (`202`) y monotonía estricta sin duplicados en `workflow_events.aggregate_version`. |

---

## 2. Matriz de verificación de seguridad y recuperación (alcance backend `IMP-031`)

| Dominio verificado | Tipo de prueba | Escenarios cubiertos | Resultado |
|---|---|---|---|
| **Autorización y aislamiento por usuario (`RN-003`, `D04`)** | `real` (SQLite + FastAPI) | Propietario ajeno (`SOL_2`), evaluador no asignado (`EVAL_2`) y administrador no propietario/no asignado reciben `404` uniforme en detalle, documentos, contenido, procesamiento, validaciones, notificaciones e historial; `SOLICITANTE` recibe `403` en extracciones, dashboard, usuarios, auditoría y cola RPA. | **PASS** |
| **JWT y principales técnicos (`D03`, `D05`, `D07`, `D16`)** | `real` (SQLite + FastAPI) | Rechazo `401` de `alg=none`/firma inválida/expirado/token desconocido; invalidación inmediata tras desactivación y degradación de rol viva en SQLite; aislamiento estricto entre `HumanBearer`, `UiPathBearer`, `N8nBearer` (`403` cruzado) y bloqueo de `N8N_WEBHOOK_TOKEN` en todas las rutas entrantes. | **PASS** |
| **Protección documental (`RN-004`, `RN-006`, `D10`, `D12`)** | `real` (PyMuPDF + Pillow + FS temporal) | MIME spoofing (`415`), shell script disfrazado de PDF (`415`), PDF cifrado AES-256 (`422`), PDF corrupto (`422`), PDF de 11 páginas (`422`), nombre con traversal `..\..\etc\passwd.pdf` sanitizado en BD y `Content-Disposition`, cabeceras `Cache-Control: private, no-store` y `X-Content-Type-Options: nosniff`, texto con prompt injection incapaz de eludir `RN-R08`. | **PASS** |
| **Idempotencia (`A05`), ETag y concurrencia (`A04`)** | `real` (SQLite + FastAPI) | Falta de `If-Match` (`428`), `If-Match` obsoleto (`412`), replay exacto (`200`/`201`/`202`), conflicto de payload con misma `Idempotency-Key` (`409`), versiones CAS sin desfase (`DEF-03`). | **PASS** |
| **Recuperación de trabajos IA (`A07`)** | `real` (SQLite + reinicio de app) + `mock` (puerto IA) | Caída simulada con lease expirado en `RUNNING`: el intento obsoleto se descarta (`_publish_success == False`); al iniciar nueva instancia FastAPI (`lifespan`), el lease vencido se recupera a `QUEUED` y el trabajo completa hasta `EN_EVALUACION`. | **PASS** |
| **Callbacks RPA/n8n, resultados inciertos y auditoría (`RN-017`, `RN-019`, `RN-020`)** | `real` (SQLite + FastAPI) + `mock` (`httpx.MockTransport` n8n timeout) | Rechazos RPA (`409`/`422`) y n8n (`409`) persistidos en `audit_logs` y consultables en `E09`; timeout outbox marca `UNCERTAIN` + `HELD` preservando `REGISTRADO` (`RN-019`) y resuelve a `ACCEPTED` en callback tardío legítimo. | **PASS** |
| **Ausencia de secretos (`D16`)** | `estático` + `real` | `Settings` enmascara todos los secretos (`SecretStr`), no declara ni consume `RESEND_API_KEY`; `JsonStructuredFormatter` redacta `Bearer`, `re_*`, contraseñas y cabeceras; `check_secrets_guard.py --tracked` `0` hallazgos. | **PASS** |
| **Persistencia SQLite (`D08`) y Backup/Restore aislados** | `real` (SQLite + FS temporal) | `PRAGMA foreign_keys=1`, `PRAGMA journal_mode=delete`, `PRAGMA integrity_check=ok`, `PRAGMA foreign_key_check=[]`; backup online `sqlite3.Connection.backup()` + copia de `DOCUMENT_STORAGE_PATH` restaurados en directorio limpio con paridad exacta de estado `REGISTRADO`, historial, dashboard, auditoría y SHA-256 byte a byte de los documentos descargados por HTTP. | **PASS** |

---

## 3. Verificación independiente del contrato RPA por HTTP real (sin UiPath)

- **Suite:** `backend/tests/test_rpa_http_contract_independent.py` (`test_independent_rpa_http_contract_over_real_tcp_loopback`)
- **Tipo:** `real` (servidor Uvicorn real en puerto loopback efímero `127.0.0.1:<port>`, SQLite temporal, almacenamiento temporal, cliente independiente `httpx.Client` sobre TCP; puerto IA y webhook n8n simulados).
- **Cobertura acreditada:**
  1. Autenticación técnica `UiPathBearer`: sin cabecera (`401`), token inválido (`401`), `N8N_API_TOKEN`/`N8N_WEBHOOK_TOKEN`/JWT humano (`403`), token válido (`204` en cola vacía).
  2. `POST /api/v1/rpa/jobs/claim`: modo inicial `REGISTER`, `leaseUntil` UTC, `snapshot` mínimo contractual (`expedientCode`, `procedureCode`, `approvedAmountMinor`, `currency`), replay idempotente activo (`200`), rechazo `409` al reusar la clave tras finalizar el intento, y transición obligatoria a modo `RECONCILE` tras expiración de lease / `UNCERTAIN`.
  3. `POST /api/v1/rpa/jobs/{id}/result`: validación de payloads incompletos (`422`), `attemptId` inválido (`409` + auditoría), `portalExpedientCode` discordante (`422` + auditoría), `FAILED` → `ERROR_RPA`, rechazo de callback con lease expirado (`409` + `RPA_STALE_RESULT_REJECTED`), `REGISTERED` → `REGISTRADO` con replay exacto (`200`), rechazo de contradicción (`409` + auditoría) y bloqueo de `externalCode` duplicado entre expedientes (`409` + auditoría).
  4. `POST /api/v1/rpa/jobs/{id}/retry` y `GET /api/v1/rpa/jobs` (`E06`): autorización exclusiva `ADMINISTRADOR` (`403` para evaluador), control optimista `If-Match`/`ETag` (`412` obsoleto, `202` vigente), recuperación automática de leases expirados y trazabilidad completa en `GET /api/v1/audit` (`E09`) e historial del expediente sin colisiones de `aggregate_version`.
- **Límite honesto:** no sustituye la prueba física con UiPath Attended Robot y portal legacy real (`IMP-021` / `IMP-023`, responsabilidad de Jennifer).
