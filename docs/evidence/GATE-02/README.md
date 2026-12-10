# Registro de Evidencias y Cierre Formal — GATE-02 (`PH-02`)

**Fecha de evaluación y cierre:** 2026-12-09 (`America/Lima`)  
**Fase evaluada:** `PH-02 — Identity, Catalog & Expedient Intake` (`IMP-008` a `IMP-012`)  
**Responsable de evaluación técnica e integración:** `AGY-01 — Backend & Architecture`  
**Autorización humana:** Aprobación condicional expresa del responsable del proyecto para el cierre formal de `GATE-02` al cumplirse íntegramente todos sus criterios originales y la revisión técnica de `IMP-012` / PR #7.  
**Contrato vigente verificado:** `v1.0.0` ([manifest-v1.0.0.json](../../contracts/manifest-v1.0.0.json), `18/18` artefactos congelados intactos por SHA-256)  
**Base integrada verificada en `main`:** `72168ca9b6f2831266a49ee48717ec0486891859` (`Merge pull request #7 from Omar-Cc/feat/imp-012-document-intake`)  
**CI real sobre `main` integrado:** `run 48472718589` (`4/4 PASS` — Integrity `6s`, Backend `59s` con `108/108` Pytest y Alembic `0` drift, Frontend `1m8s` con `45/45` Vitest y build `838ms`, Docker Compose Smoke `1m41s` — [ver run](https://github.com/Omar-Cc/docuflow-ai/actions/runs/48472718589))  
**Veredicto final:** **`PASS` — `GATE-02` CERRADO FORMALMENTE** (habilita el inicio controlado de `PH-03`, comenzando por `IMP-013`).

---

## 1. Matriz de trazabilidad `TC-01` a `TC-05` (definiciones originales §18)

Fuente normativa de casos: [docs/roadmap/sections/18-pruebas-e2e.md](../../roadmap/sections/18-pruebas-e2e.md).

| ID | Criterio original (§18) | Pruebas ejecutadas | Tipo de prueba | Evidencia concreta | SHA correspondiente | Resultado | Limitación pendiente |
|---|---|---|---|---|---|---|---|
| **TC-01** | **Inicio/cierre de sesión por tres roles, token expirado** → Acceso solo autorizado; logout conforme ADR (`D03`). | 1) Pytest `test_identity_auth.py` + `test_identity_jwt.py` (login 3 roles, `401` credenciales/expirado/firma/alg, desactivación inmediata, ausencia `/auth/logout`).<br>2) Smoke HTTP real Uvicorn `13/13` (`IMP-008`).<br>3) Vitest `auth.test.tsx` (`14` pruebas).<br>4) Smoke E2E navegador Chrome ↔ FastAPI `9/9` (`IMP-009`: 3 roles, navegación/denegación, logout sin `/logout` con storage vacío, expiración JWT real `401`, recarga `D03`) y `21/21` (`IMP-012`: logout + limpieza + `4/4` Blob URLs revocados). | `real` (Pytest SQLite + Uvicorn HTTP + Chrome E2E) + `mock` (Vitest) | [IMP-008.md](../../handoffs/IMP-008.md) §9–§10 · [IMP-009.md](../../handoffs/IMP-009.md) §7–§8 · [01–05 PNGs](../IMP-009/) · [IMP-012/README.md](../IMP-012/README.md) · CI `run 48472718589` | `83b9641` (`IMP-008`) · `a3027d4` (`IMP-009`) · `72168ca` (`IMP-012` / `main`) | **PASS** | Automatización integral en suite Playwright (`tests/e2e/`) reservada a `IMP-032`. Conforme a `D03`, un JWT emitido para cuenta activa conserva vigencia residual hasta `exp` (`15 min`) tras logout cliente (desactivación en DB invalida en el acto). |
| **TC-02** | **Solicitante intenta consultar otro expediente o descargar su original** → Denegación; sin fuga de datos. | 1) Pytest `test_identity_authorization.py` (`test_rbac_ownership_assignment_and_non_disclosure_matrix`), `test_expedients_assignment_and_visibility.py` (`test_rbac_create_visibility_direct_access_and_admin_unassigned_queue`) y `test_documents_authorization.py` (`test_cross_owner_admin_out_of_scope_and_unsubmitted_draft_isolation_return_404`, `test_unauthenticated_401_and_role_forbidden_403_and_technical_token_rejection`): solicitante B intenta `GET /expedients/{id}`, `GET /expedients/{id}/documents`, `GET /documents/{id}/content` y `POST /documents` sobre expediente de solicitante A → `404` uniforme + auditoría `AUTHZ_ACCESS_DENIED`.<br>2) Smoke HTTP real `12/12` (`IMP-011`: `401` sin token, `404` admin no asignado y evaluador en borrador, `403` carga por admin).<br>3) Smoke E2E navegador Chrome ↔ FastAPI (`IMP-012`: `E2E-16`–`E2E-17`, bloqueo `RoleGuard` en `/expedients/new` y `404` uniforme ante UUID de expediente ajeno) + Vitest `intake.test.tsx`. | `real` (Pytest SQLite + Uvicorn HTTP + Chrome E2E) + `mock` (Vitest) | [IMP-010.md](../../handoffs/IMP-010.md) §6–§7 · [IMP-011.md](../../handoffs/IMP-011.md) §4, §7 · [11-acceso-denegado.png](../IMP-012/11-acceso-denegado.png) · [IMP-012/README.md](../IMP-012/README.md) · CI `run 48472718589` | `83b9641` · `df96407` · `1239f11` · `72168ca` | **PASS** | El aislamiento entre dos cuentas `SOLICITANTE` distintas está verificado con prueba `real` en Pytest (`test_documents_authorization.py`); en navegador E2E se ejercitó el acceso cruzado con cuenta `ADMINISTRADOR` no asignado (semilla estándar de 3 cuentas). La automatización multi-usuario en Playwright queda para `IMP-032`. |
| **TC-03** | **Crear y guardar DF-01 y DF-02** → Código único, catálogo de requisitos y borrador persistente. | 1) Pytest `test_procedures_catalog.py` (`DF-01` 3 requisitos + `DF-02` 2 requisitos, seed idempotente) y `test_expedients_drafts.py` (creación `DF-01`/`DF-02`, unicidad concurrente `EXP-YYYY-NNNNNN` + UUIDv4, idempotencia `A05`, recuperación `RF-005`).<br>2) Smoke HTTP real `14/14` (`IMP-010`) y verificación conjunta `createDocuFlowApiClient`↔FastAPI `9/9`.<br>3) Vitest `intake.test.tsx` (`12` pruebas).<br>4) Smoke E2E navegador Chrome ↔ FastAPI `21/21` (`IMP-012`: alta y recuperación de `DF-01` `EXP-2026-000001` y `DF-02` `EXP-2026-000002`, navegación por UUID y persistencia verificada tras reinicio controlado de Uvicorn). | `real` (Pytest SQLite + Uvicorn HTTP + Chrome E2E + reinicio) + `mock` (Vitest) | [IMP-010.md](../../handoffs/IMP-010.md) §6–§7 · [IMP-012/README.md](../IMP-012/README.md) · [01-catalogo-tramites.png](../IMP-012/01-catalogo-tramites.png) · [02-creacion-df01.png](../IMP-012/02-creacion-df01.png) · [06-creacion-df02.png](../IMP-012/06-creacion-df02.png) · [08-mis-expedientes-reales.png](../IMP-012/08-mis-expedientes-reales.png) · [09-recuperacion-borrador.png](../IMP-012/09-recuperacion-borrador.png) | `df96407` (`IMP-010`) · `72168ca` (`IMP-012` / `main`) | **PASS** | `E01` (`PATCH /api/v1/expedients/{id}`) permanece diferida por contrato `v1.0.0`; `RF-005` queda cubierto mediante `createExpedient`, `getExpedient`, `E02`, `uploadDocument` y `getDocumentContent`. |
| **TC-04** | **Subir archivo corrupto, MIME falso, mayor a 10 MB o PDF >10 páginas** → Rechazo controlado, sin archivo activo huérfano. | 1) Pytest `test_documents_validation_and_storage.py`: MIME falso/extensión engañosa (`415`), vacío/corrupto/PDF cifrado/bomba imagen (`422`), fronteras exactas `10 000 000` bytes / `10` páginas y desbordes (`413`/`422`), nombres hostiles/path traversal/symlinks y rollback/compensación/reconciliación de huérfanos (`0` filas activas y `0` blobs huérfanos).<br>2) Smoke HTTP real `12/12` (`IMP-011`: `415` MIME falso, `422` PDF 11 pp, PDF cifrado y slot ajeno).<br>3) Smoke E2E navegador Chrome ↔ FastAPI (`IMP-012`: `E2E-09`–`E2E-12`, >10 MB rechazado, PDF 11 pp rechazado por PDF.js, `.pdf` engañoso rechazado autoritativamente con `HTTP 415 UNSUPPORTED_MEDIA`, conflicto `412 STALE_VERSION`) + Vitest `intake.test.tsx`. | `real` (Pytest SQLite+FS + Uvicorn HTTP + Chrome E2E) + `mock` (Vitest) | [IMP-011.md](../../handoffs/IMP-011.md) §5–§7 · [IMP-012/README.md](../IMP-012/README.md) · [10-error-archivo-invalido.png](../IMP-012/10-error-archivo-invalido.png) · CI `run 48472718589` | `1239f11` (`IMP-011`) · `72168ca` (`IMP-012` / `main`) | **PASS** | Sin limitaciones bloqueantes para `GATE-02`. Pruebas de resiliencia ante caída abrupta de contenedor y restore corresponden a `IMP-031`/`IMP-032`. |
| **TC-05** | **Abrir PDF/imagen y sustituir documento** → Acceso autorizado, hash y versión original preservados. | 1) Pytest `test_documents_custody_api.py`: carga PDF/JPEG/PNG, `GET /documents/{id}/content` con `Cache-Control: private, no-store` y `X-Content-Type-Options: nosniff`, versionado append-only `RN-006` (`v1`, `v2`), consulta `E02` (`includeVersions=true`) y concurrencia CAS/idempotencia.<br>2) Smoke HTTP real `12/12` con reinicio controlado (`IMP-011`: descarga de `v1`, `v2` y PNG con SHA-256 idéntico pre y post reinicio).<br>3) Smoke E2E navegador Chrome ↔ FastAPI `21/21` (`IMP-012`: visor autenticado React-PDF `1/2`, sustitución `DOC-R01` a `v2` 3 pp preservando `v1` consultable en **Versiones documentales**, visor autenticado imagen PNG en `DF-02`, apertura de `v2` tras reinicio de Uvicorn, `4/4` Blob URLs revocados) + Vitest `intake.test.tsx`. | `real` (Pytest SQLite+FS + Uvicorn HTTP + Chrome E2E + reinicio) + `mock` (Vitest) | [IMP-011.md](../../handoffs/IMP-011.md) §3, §7 · [IMP-012/README.md](../IMP-012/README.md) · [04-vista-pdf-autenticada.png](../IMP-012/04-vista-pdf-autenticada.png) · [05-versiones-documentales.png](../IMP-012/05-versiones-documentales.png) · [07-vista-imagen-autenticada.png](../IMP-012/07-vista-imagen-autenticada.png) | `1239f11` (`IMP-011`) · `72168ca` (`IMP-012` / `main`) | **PASS** | La política definitiva de archivado/retención a largo plazo queda fuera del MVP 1.0 conforme a contrato; `RN-006` garantiza inmutabilidad total de originales durante todo el ciclo. |

---

## 2. Verificación de los 6 criterios originales de `GATE-02` (§15)

| # | Criterio obligatorio de `GATE-02` | Estado | Evidencia consolidada |
|---|---|---|---|
| 1 | Login y logout por los tres roles (`SOLICITANTE`, `EVALUADOR`, `ADMINISTRADOR`) | **PASS** | `IMP-008` (`83b9641`), `IMP-009` (`a3027d4`), `IMP-012` (`72168ca`) — Pytest + HTTP + Chrome E2E reales (`TC-01`). |
| 2 | Creación y recuperación de borrador `DF-01` | **PASS** | `IMP-010` (`df96407`), `IMP-011` (`1239f11`), `IMP-012` (`72168ca`) — `EXP-2026-000001` (`DOC-R01`–`DOC-R03`) persistido tras reinicio (`TC-03`). |
| 3 | Creación y recuperación de borrador `DF-02` | **PASS** | `IMP-010` (`df96407`), `IMP-011` (`1239f11`), `IMP-012` (`72168ca`) — `EXP-2026-000002` (`DOC-C01`–`DOC-C02`, PDF + PNG) persistido tras reinicio (`TC-03`). |
| 4 | Acceso a documentos originales únicamente por usuarios autorizados | **PASS** | `IMP-008`, `IMP-011`, `IMP-012` — `401/403/404` uniforme, `private, no-store`, `nosniff`, `Authorization: Bearer`, bloqueo de MIME no seguro y revocación `4/4` de Blob URLs (`TC-02`, `TC-05`). |
| 5 | Rechazo de archivos inválidos | **PASS** | `IMP-011`, `IMP-012` — `413`/`415`/`422` ante MIME falso, >10 MB, PDF >10 páginas, corruptos, cifrados y slot inválido con `0` registros activos ni huérfanos (`TC-04`). |
| 6 | Ausencia de pérdida de originales o versiones documentales | **PASS** | `IMP-011`, `IMP-012` — versionado append-only `RN-006` (`v1` y `v2` íntegros por SHA-256 antes y después de reinicio controlado; reconciliador nunca elimina blobs referenciados) (`TC-05`). |

---

## 3. Verificación consolidada `IMP-008` a `IMP-012` (`T-IMP`, `CA-IMP` y DoD)

| Unidad | PR / SHA en `main` | CI verificado | `T-IMP` | `CA-IMP` | Definition of Done | Estado definitivo |
|---|---|---|---|---|---|---|
| **IMP-008** | PR #3 · `83b9641` | `48446808983` (`4/4 PASS`) | **PASS** | **Cumplido** | **Cumplido** | **verificado** |
| **IMP-009** | PR #5 · `a3027d4` | `48454863713` (`4/4 PASS`) | **PASS** | **Cumplido** | **Cumplido** | **verificado** |
| **IMP-010** | PR #4 · `df96407` | `48454863713` (`4/4 PASS`) | **PASS** | **Cumplido** | **Cumplido** | **verificado** |
| **IMP-011** | PR #6 · `1239f11` | `48462084027` (`4/4 PASS`) | **PASS** | **Cumplido** | **Cumplido** | **verificado** |
| **IMP-012** | PR #7 · `72168ca` | `48470021803` (PR) · `48472718589` (`main` `4/4 PASS`) | **PASS** | **Cumplido** | **Cumplido** | **verificado** |

> **Observación de equivalencia del árbol integrado:** `git diff d352780ba807cbbeceb0c751f5275fd05727370e 72168ca9b6f2831266a49ee48717ec0486891859` es vacío (0 diferencias). Las evidencias E2E reales `21/21 PASS` de `IMP-012` aplican íntegramente sobre el árbol integrado en `main`, confirmadas además por CI real `4/4 PASS` (`108/108` Pytest, `45/45` Vitest, Alembic `0` drift, build `838ms`, Docker Compose Smoke y `18/18` contratos congelados intactos).

---

## 4. Riesgos residuales y pendientes trasladados

1. **Preservados de `GATE-00` (avance condicionado vigente, NO `PASS` incondicional):**
   - `OBL-02` (`.env` con credenciales reales de integraciones externas para `IMP-014`/`IMP-023`/`IMP-025`).
   - `OBL-03` (`ENV2-02` RAM histórica aceptada en `INT/E2E` sin modificar `.wslconfig`, Docker Desktop ni Windows).
   - `OBL-04` (obligaciones finales de distribución/licencia `PyMuPDF 2.2` `D10` en `GATE-07`/`IMP-033`/`IMP-035`).
   - `OBL-05` (UiPath `UP-05`/`UP-08` en `IMP-023`).
   - `OBL-06` (publicación GHCR `PF-24` diferida a `IMP-033`).
   - `OBL-07` (evidencias académicas externas de `IMP-001` en `GATE-08`).
2. **Decisiones de alcance preservadas:**
   - Refinamiento estético UX/UI pospuesto (`IMP-007.1`) hasta completar funcionalidades MVP antes de aceptación final.
   - `E01` (`PATCH /api/v1/expedients/{id}`) diferida en contrato `v1.0.0`.
   - Módulos futuros (`review`, `dashboard`, `automation`, `admin/*` y widgets resumen en `/`) conservan datos simulados señalizados hasta sus unidades respectivas (`IMP-018`, `IMP-020`, `IMP-026`–`IMP-028`).
   - Consolidación de pruebas E2E automatizadas en Playwright (`tests/e2e/`) corresponde a `IMP-032`.

---

## 5. Preparación documental de `IMP-013` (`PH-03-B01`)

`GATE-02` habilita el arranque de `IMP-013` (`AGY-01` en rama `feat/imp-013-ai-workflow` dentro de `C:\Users\USER\Omar\proyectos\docuflow-ai-backend`, aún sin iniciar implementación).

### Componentes existentes a reutilizar en `IMP-013`

| Área | Archivo / componente existente en `main` | Uso previsto en `IMP-013` |
|---|---|---|
| **Máquina de estados y enums** | `backend/app/core/constants.py` (`PublicState`, `ProcessingJobStatus`, `WorkflowEventType`, `AuditActorKind`) + [state-machine.md](../../domain/state-machine.md) | Transiciones `BORRADOR/OBSERVADO → PRESENTADO → EN_PROCESAMIENTO_IA → EN_EVALUACION` y ciclo interno `QUEUED → RUNNING → SUCCEEDED / FAILED`. |
| **Modelos de expedientes** | `backend/app/db/models.py` (`Expedient`, `WorkflowEvent`) + `backend/app/modules/expedients/repository.py` (`bump_version_cas`, `get_by_id`) | Actualización atómica de `state`, `version`, `current_revision_no`, `effective_input_seq` y eventos `ExpedientSubmitted`, `IaProcessingStarted`, `IaProcessingCompleted`. |
| **Revisiones y snapshots documentales** | `backend/app/db/models.py` (`Document`, `DocumentRevision`, `RevisionDocument`) + `backend/app/modules/documents/repository.py` | Fijar snapshot inmutable por revisión de la última versión disponible por slot (permitiendo faltantes conforme a `RN-005`) y lectura de documentos fijados. |
| **Modelos de trabajos IA** | `backend/app/db/models.py` (`ProcessingJob`, `ProcessingAttempt`, `ExtractionResult`) | Cola durable SQLite (`UQ(revision_id)`), intentos con `lease_until` e índice parcial `ix_processing_attempts_open_lease`, `active_attempt_id` y `published_attempt_id`. |
| **ETag e If-Match (`A04`)** | `backend/app/core/etag.py` (`parse_if_match`, `assert_matching_version`, `format_etag`) | Precondición obligatoria `If-Match` (`428`/`412`) y cabecera `ETag` en `/submit` y `/process`. |
| **Idempotencia (`A05`)** | `backend/app/core/idempotency.py` (`parse_idempotency_key`, `compute_request_hash`, `resolve_idempotency`, `record_idempotency`) | Ventana REST `24 h` para `/submit` y `/process` (replay exacto, `409` en conflicto). |
| **Transacciones SQLite (`D08`)** | `backend/app/db/session.py` (`DatabaseManager.transaction_scope`, `PRAGMA foreign_keys=ON`, `journal_mode=DELETE`, `busy_timeout=5000`) | Transacciones breves sin red ni llamadas externas abiertas dentro de transacción; claim atómico y recuperación de leases vencidos en worker de un proceso. |
| **Auditoría (`RN-020`)** | `backend/app/audit/service.py` (`record_audit_event`) + `backend/app/core/logging.py` | Registro atómico y sanitizado de presentación, solicitud/reintento, claim, fallos recuperables y descartes de resultados obsoletos. |
| **Timeouts y leases (`A07`)** | `backend/app/core/config.py` (`Settings`: `gemini_timeout_seconds=45`, `ia_attempt_seconds=120`, `ia_lease_seconds=150`, `ia_max_auto_retries=2`) | Presupuesto temporal del intento, cálculo de `lease_until`, margen de cierre CAS y cupo de reintentos automáticos (`5 s` / `20 s` + jitter acotado `20 %`). |
| **Identidad y autorización (`D03`/`D04`)** | `backend/app/modules/identity/dependencies.py` y `policies.py` (`get_current_human`, `authorize_expedient_or_raise`, `ExpedientAction`) | Propietario en `BORRADOR`/`OBSERVADO` para `/submit`; `ADMINISTRADOR` autorizado para `/process`; alcance propio/asignado (sin ampliar a vista de asignación) para `E03` `/processing`. |

### Operaciones contractuales confirmadas para `IMP-013` (`OpenAPI v1.0.0`)

1. `POST /api/v1/expedients/{id}/submit` (`operationId: submitExpedient`): sin cuerpo; requiere `HumanBearer` (propietario en `BORRADOR` u `OBSERVADO`), `If-Match` y `Idempotency-Key`; responde `202 Accepted` (`SubmitResult`) + `ETag`; fija `DocumentRevision` + `RevisionDocument` + `ProcessingJob(QUEUED)` + `ExpedientSubmitted` en una transacción, admitiendo faltantes (`RN-005`).
2. `POST /api/v1/expedients/{id}/process` (`operationId: requestProcessing`): sin cuerpo; requiere `HumanBearer` (`ADMINISTRADOR` autorizado sobre el expediente), `If-Match` y `Idempotency-Key`; responde `202 Accepted` (`ProcessingResult`) + `ETag`; reutiliza el trabajo de la revisión actual sin duplicar intentos y reencola si está `FAILED`.
3. `GET /api/v1/expedients/{id}/processing` (`operationId: getExpedientProcessing`, ampliación `E03`): query opcional `revisionId`; requiere `HumanBearer` (propio/asignado); responde `200 OK` (`ProcessingView`: `revisionId`, `jobId`, `status`, `state`, `version`, `recoverable`, `updatedAt`) sin exponer payloads, leases ni detalles internos de proveedor.

> **Frontera de simulación en `IMP-013`:** `IMP-013` debe implementar un puerto/adaptador de extracción con un **extractor simulado explícito y claramente identificado** exclusivo para pruebas de orquestación, recuperación, timeouts y resultados obsoletos. La integración real con **Google Gemini (`gemini-3.1-flash-lite`)** y los 6 esquemas DOC corresponde exclusivamente a **`IMP-014`**.
