# Handoff — Entrega Acelerada Frontend, Automatizaciones y Observabilidad (`IMP-018`, `IMP-020`, `IMP-025`, `IMP-026`, `IMP-027`, `IMP-028`, `IMP-030`)

- **Identidad ejecutora:** `AGY-02 — Frontend & Integration`
- **Responsable:** Omar
- **Rama:** `feat/accelerated-frontend-integrations` (desde `main` `a19e6c5`, con `IMP-012` integrada vía PR #7 `72168ca`)
- **Contrato consumido:** `v1.0.0` (`docs/contracts/manifest-v1.0.0.json`, 18/18 artefactos SHA-256 intactos)
- **Restricciones respetadas:** cero cambios en `backend/**`, cero cambios concurrentes en `docs/roadmap/implementation-status.md`, `.agents/` y `skills-lock.json` preservados, cero instalación/implementación de UiPath, cero refinamiento UX/UI integral, cero modificaciones al SO o Docker Desktop.

---

## 1. Alcance completado

### Bloque A — Interfaz funcional de análisis, evaluación y decisión (`IMP-018`, `IMP-020`)
- **`frontend/src/features/review/`:**
  - `hooks.ts`, `constants.ts`, `errors.ts`: hooks TanStack Query/Mutation estrictamente tipados contra OpenAPI `v1.0.0` (`/submit`, `/process`, `/processing` con polling automático mientras el trabajo está en `QUEUED`/`RUNNING` o estado `PRESENTADO`/`EN_PROCESAMIENTO_IA`, `/extractions`, `/validations`, `PATCH /extractions/{id}`, `POST /review`, `/notifications`, `POST /rpa/jobs/{id}/retry`).
  - `ProcessingStatusPanel.tsx`: estado del trabajo IA, indicador de polling automático, reintento manual autorizado exclusivo para `ADMINISTRADOR` en fallos recuperables (`POST /process` con `If-Match` + `Idempotency-Key`).
  - `ExtractionReviewPanel.tsx`: clasificación y cobertura de slots obligatorios (`DF-01`/`DF-02`) con alertas explícitas de documentos faltantes (`RN-005`/`RN-011`), campos extraídos `original` vs `effective`, marcadores de campos `null`/ilegibles (`RN-009`), anclas de evidencia clickeables (`Pág. X`) sincronizadas con el visor autenticado (`PdfPreviewFrame` con `targetPage`), tablas de ítems `DOC-C01`/`DOC-C02`, y formulario inline de corrección humana (`PATCH /api/v1/extractions/{id}` con RFC 6901 JSON Pointer, motivo obligatorio `RN-010`, `If-Match` e `Idempotency-Key`, disparando revalidación inmediata).
  - `ValidationFindingsPanel.tsx`: snapshot determinista (`READY`/`NOT_READY`, `inputSeq`), conteo de hallazgos conformes, bloqueantes (`RN-011`) y alertas de duplicidad (`RN-R06`).
  - `ReviewDecisionPanel.tsx`: formulario React Hook Form + Zod (`reviewRequestSchema`) para `APPROVE`, `OBSERVE` y `REJECT`, validando motivo obligatorio (`RN-013`), bloqueo local informativo si existen hallazgos bloqueantes (`RN-011`), nota humana obligatoria de revisión ante alerta `RN-R06`, y confirmación exclusiva desde servidor (`ReviewResult` con `rpaJobId` atómico D02).
  - `ReviewCenterPage.tsx` (`/review`): bandeja real de evaluación conectada a `GET /api/v1/expedients` con filtros rápidos por estado, trámite, búsqueda por código y paginación por cursor.
- **`frontend/src/features/expedients/ExpedientDetailPage.tsx`:**
  - Presentación (`BORRADOR → PRESENTADO`) con aviso explícito `RN-005` ante faltantes y subsanación (`OBSERVADO → PRESENTADO`, `RN-014`) mostrando el último motivo de observación registrado en historial.
  - Pestañas activas: **Documentos y checklist**, **Versiones documentales**, **Análisis y evaluación**, **RPA y notificaciones** (`ExpedientAutomationPanel.tsx`) e **Historial**.

### Bloque B — Automatizaciones n8n/Resend y Centro de Automatización (`IMP-025`, `IMP-026`)
- **`automation/n8n/workflows/` (`IMP-025`, ADR D16):**
  - `docuflow-notifications-router.json`: webhook `POST /webhook/docuflow-notifications` con validación v1, idempotencia persistente (`202` replay / `409` conflicto / `422` inválido), plantillas `WF-01`/`WF-02`/`WF-03`, envío **Resend REST** (`POST https://api.resend.com/emails`, `Idempotency-Key`, timeout 10 s, `followRedirects: false`), clasificación estricta `ACCEPTED`/`FAILED`/`UNCERTAIN` y callback autenticado `POST /api/v1/notifications/{id}/result`.
  - Workflows individuales exportables sin secretos: `wf-01-observacion.json`, `wf-02-rechazo.json`, `wf-03-registro-confirmado.json`.
  - Documentación de importación y credenciales privadas en `automation/n8n/README.md`.
- **`frontend/src/features/automation/` (`IMP-026`):**
  - `AutomationCenterPage.tsx` (`/automation`, solo `ADMINISTRADOR`): tabla real de cola RPA (`GET /api/v1/rpa/jobs`, E06) con filtros por estado/código y paginación; diálogo de reintento autorizado (`POST /api/v1/rpa/jobs/{id}/retry` con `If-Match`, `Idempotency-Key`, motivo y advertencia `RECONCILE` para `UNCERTAIN`); consulta de notificaciones por expediente (`GET /api/v1/expedients/{id}/notifications`, E05) y guía operativa separando `APROBADO` ≠ `REGISTRADO` y `RN-019`.

### Bloque C — Administración y Dashboard operativo (`IMP-027`, `IMP-028`)
- **`frontend/src/features/admin/` (`IMP-027`):**
  - `UsersPage.tsx` (`/admin/users`): listado, filtros (`role`, `isActive`, `q`), alta (`POST /api/v1/users`) y edición/activación/desactivación versionada (`PATCH /api/v1/users/{id}` con `If-Match`).
  - `AssignmentsPage.tsx` (`/admin/assignments`): cola mínima sin asignar (`assignmentState=UNASSIGNED`), pestaña de reasignación y diálogo auditado (`PATCH /api/v1/expedients/{id}/assignment` con evaluadores/administradores activos elegibles por D04, `If-Match` y motivo).
  - `AuditPage.tsx` (`/admin/audit`): consulta filtrable (`action`, `correlationId`, `from`, `to`) con paginación por cursor.
- **`frontend/src/features/dashboard/DashboardPage.tsx` (`IMP-028`):**
  - Consumidor real de `GET /api/v1/dashboard/summary` (aislado por alcance `ASSIGNED` / `GLOBAL`) con filtros de trámite (`DF-01`/`DF-02`) y periodo sobre expedientes reales, gráfico Recharts, separación explícita entre etapa administrativa y etapa RPA, estados vacíos/error honestos y cero estadísticas fabricadas.
  - `OverviewPage.tsx` y `config/navigation.ts` actualizados sin datos mock en vistas operativas.

### Bloque D — Docker Compose, Prometheus y Grafana (`IMP-030`)
- **`compose.yaml`:** conserva `backend` + `frontend` por defecto (100% compatible con smoke CI sin fugar `RESEND_API_KEY`) e incorpora servicios bajo perfiles (`automation`, `observability`, `full`):
  - `n8n` (`127.0.0.1:5678`, volumen `docuflow_n8n_data`, `/workflows:ro`, `N8N_METRICS=true`, consumidor exclusivo de `RESEND_API_KEY`).
  - `prometheus` (`127.0.0.1:9090`, volumen `docuflow_prometheus_data`, red `docuflow_monitoring`).
  - `grafana` (`127.0.0.1:3001`, volumen `docuflow_grafana_data`, provisioning declarativo).
- **`deploy/docker/compose.legacy-portal.example.yaml`:** override sin conflictos listo para acoplar `legacy-portal` (`127.0.0.1:8081`) cuando Jennifer entregue su componente.
- **`monitoring/prometheus/`:** `prometheus.yml` (jobs `prometheus`, `docuflow-backend`, `docuflow-n8n`) y `alerts.yml`.
- **`monitoring/grafana/`:** provisioning datasource + dashboards y 3 JSON funcionales:
  1. `01-infrastructure-devops.json`
  2. `02-containers-services.json`
  3. `03-application-ai-automation.json`
- **`monitoring/METRICS_CONTRACT.md`:** contrato de nombres y etiquetas de baja cardinalidad alineado con `backend/app/core/metrics.py` y coordinado con AGY-01 para `IMP-029`.

---

## 2. Evidencia de verificación (clasificación estricta)

| Verificación | Tipo | Resultado |
|---|---|---|
| `python scripts/verify_roadmap.py` | `estático` | **PASS** (58 fragmentos, 35 fichas, Word íntegro) |
| `python scripts/verify_contracts.py` | `estático` | **PASS** (18/18 hashes SHA-256 `v1.0.0`) |
| `python scripts/check_secrets_guard.py --tracked` | `estático` | **PASS** (0 secretos/archivos prohibidos) |
| Validación sintáctica JSON/YAML (`workflows/*.json`, `dashboards/*.json`, `prometheus/*.yml`, `compose*.yaml`) | `estático` | **PASS** |
| `docker compose --env-file .env.example config` (default CI sin `RESEND_API_KEY`) | `estático` | **PASS** (`hasResendDefault=False`) |
| `docker compose --env-file .env.example --profile full config` y override `legacy-portal` | `estático` | **PASS** |
| `pnpm --dir frontend format:check`, `typecheck`, `lint`, `build` | `estático` / `real build` | **PASS** (0 errores, 0 warnings, `pdf.worker.min-*.mjs` local, 0 secretos en `dist/`) |
| `pnpm --dir frontend test` (Vitest) | `mock` | **PASS 54/54** (45 pruebas previas conservadas + 9 pruebas nuevas Bloques A/B/C) |
| FastAPI local real (`main`) ↔ SPA compilada (`vite preview`) | `real` | **PASS** (`/health`, 9/9 rutas SPA HTTP 200, login real + CORS + `/auth/me` + `/procedures` + `POST/GET /expedients`) |
| Ejecución local `docker compose --profile full up` (n8n + Prometheus + Grafana en contenedor) | `no ejecutada` localmente | Docker Desktop daemon no estaba iniciado en esta estación (validado en CI GitHub Actions para stack base y pendiente de levantar en equipo con Docker activo) |
| Integración real FE ↔ BE de `/submit`, `/process`, `/processing`, `/extractions`, `/validations`, `PATCH /extractions`, `/review`, `/rpa/jobs`, `/notifications`, `/users`, `/assignment`, `/audit`, `/dashboard/summary`, `/metrics` | `no ejecutada` (bloqueo de dependencia) | Pendiente de publicación de incrementos backend `IMP-013`–`IMP-029` por `AGY-01` |
| Envío real Resend vía n8n (`WF-01..03`) y robot UiPath Attended contra portal legacy | `no ejecutada` | Pendiente de `IMP-024` (`AGY-01`), credenciales runtime en n8n y entrega de portal legacy/robot por Jennifer |

---

## 3. Comandos de ejecución rápida

```powershell
# Desarrollo frontend contra backend local (127.0.0.1:8000)
pnpm --dir frontend dev

# Suite completa de calidad y pruebas frontend
pnpm --dir frontend format:check
pnpm --dir frontend typecheck
pnpm --dir frontend lint
pnpm --dir frontend test
pnpm --dir frontend build

# Levantar stack Docker Compose completo (backend + frontend + n8n + prometheus + grafana)
docker compose --profile full up --build -d

# Levantar stack completo + portal legacy (cuando Jennifer entregue legacy-portal/)
docker compose -f compose.yaml -f deploy/docker/compose.legacy-portal.example.yaml --profile full up --build -d

# Importar workflows n8n exportables (requiere configurar credenciales Header Auth en n8n)
docker compose exec n8n n8n import:workflow --separate --input=/workflows
```
