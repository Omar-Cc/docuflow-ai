# Base Definitiva de Demostración y Entrega a Jennifer — DocuFlow AI

- **Fecha de corte:** 2026-12-10 (`America/Lima`)
- **Responsable de integración:** `AGY-01` (Technical Lead & Release Integration Engineer)
- **Contrato congelado vigente:** `v1.0.0` ([manifest-v1.0.0.json](../contracts/manifest-v1.0.0.json), `18/18` artefactos verificados por SHA-256, `31/31` operaciones OpenAPI)
- **SHA definitivo de código integrado (`main`):** `fc38c034f9252a39c936839e95dc8296b99c03da`
  - **PR #11 (`feat/imp-031-backend-stabilization`):** merge commit `c0b2cb5ff1e289d3bd0539c77a707c37adfd3ea3` (head `2950733e3462f791e75064f5babf8cefe9983db9`, CI `48481432007` `4/4 PASS`, `130/130` Pytest).
  - **PR #12 (`feat/real-system-integration`):** merge commit `fc38c034f9252a39c936839e95dc8296b99c03da` (head `729db8119a1b3b5555d3e5cfda02510e90efc64a`, CI `48709992187` `4/4 PASS`, `54/54` Vitest, `13` evidencias reales en [real-integration/README.md](../evidence/real-integration/README.md)).
  - **CI combinado sobre `main` (`fc38c03`):** `run 48710813485` — **`4/4 PASS`** (Integridad/Contratos/Secretos, Backend `130/130` Pytest + Alembic + D10, Frontend `54/54` Vitest + Build, Docker Compose Build/Health/CORS/D10/Persistencia).
  - **Estado operativo verificado del entorno demo:** 5 servicios Docker `healthy` (`backend`, `frontend`, `n8n`, `prometheus`, `grafana`), respaldos locales de SQLite/documentos/n8n realizados, correcciones `DEF-01`–`DEF-03` desplegadas, 2 expedientes aprobados (`DF-01`/`DF-02`) con tareas RPA en `PENDING`, notificaciones `WF-01` y `WF-02` verificadas vía Resend REST, Prometheus `3/3 UP` y Grafana operativo.
  - *(Nota: el commit documental inmediatamente posterior a `fc38c03` actualiza únicamente el tracker, changelog, README y esta guía, sin cambios de código ni de contratos).*

---

## 1. Comandos de arranque Docker Compose (reproducible)

Ejecutar desde la raíz del repositorio `docuflow-ai` con un archivo `.env` privado autorizado (nunca versionado en Git):

```powershell
# Validar configuración sin imprimir secretos reales
docker compose --env-file .env.example --profile full config

# Levantar el stack completo (backend, frontend, n8n, prometheus, grafana)
docker compose --profile full up --build -d

# Si el puerto 9090 del host estuviera ocupado por otra aplicación local:
$env:PROMETHEUS_PORT = "9091"
docker compose --profile full up --build -d

# Cuando Jennifer entregue legacy-portal/Dockerfile (sin editar compose.yaml):
docker compose -f compose.yaml -f deploy/docker/compose.legacy-portal.example.yaml --profile full up --build -d
```

> **Advertencia operativa (`OBL-03`):** En equipos con RAM ajustada (`INT/E2E`), cerrar aplicaciones innecesarias antes de levantar el stack. **No** modificar `.wslconfig`, Docker Desktop ni Windows, ni eliminar volúmenes (`docuflow_sqlite_data`, `docuflow_documents_data`, `docuflow_n8n_data`, `docuflow_prometheus_data`, `docuflow_grafana_data`).

---

## 2. Inicialización idempotente de usuarios y catálogo

Las contraseñas iniciales **no existen** en el código fuente. Se ingresan interactivamente por consola protegida (`--prompt`, mínimo 12 caracteres por cuenta):

```powershell
# 1. Crear las 3 cuentas sintéticas idempotentes:
#    - solicitante.sintetico   (SOLICITANTE)
#    - evaluador.sintetico     (EVALUADOR)
#    - administrador.sintetico (ADMINISTRADOR)
docker compose exec -it backend python -m app.modules.identity.seed --prompt

# 2. Enlazar el evaluador activo por defecto a los trámites DF-01 y DF-02 (D04)
docker compose exec backend python -m app.modules.procedures.seed --bind-missing-evaluator
```

*(Alternativa sin interacción: inyectar temporalmente en la sesión las variables efímeras `DOCUFLOW_SEED_SOLICITANTE_PASSWORD`, `DOCUFLOW_SEED_EVALUADOR_PASSWORD` y `DOCUFLOW_SEED_ADMINISTRADOR_PASSWORD` y ejecutar sin `--prompt`. Nunca guardarlas en Git ni en logs).*

---

## 3. Configuración privada requerida (`.env` local, fuera de Git)

Partir de [.env.example](../../.env.example) y completar localmente únicamente las variables sensibles requeridas por cada servicio según [environment-contract.md](../contracts/environment-contract.md):

| Servicio consumidor | Variables privadas requeridas (sin valores en Git) | Regla de aislamiento |
|---|---|---|
| **Backend (`FastAPI`)** | `JWT_SECRET_KEY` (>= 32 bytes HS256), `GEMINI_API_KEY`, `UIPATH_API_TOKEN`, `N8N_WEBHOOK_TOKEN`, `N8N_API_TOKEN` | Tres tokens técnicos estrictamente distintos (`UIPATH_API_TOKEN` ≠ `N8N_WEBHOOK_TOKEN` ≠ `N8N_API_TOKEN`). **Nunca** inyectar `RESEND_API_KEY` en backend. |
| **n8n (`automation`)** | `N8N_ENCRYPTION_KEY`, `EMAIL_FROM`, `EMAIL_TEST_RECIPIENT`, `RESEND_API_KEY` | Consumidor **exclusivo** de `RESEND_API_KEY` en runtime (ADR D16). Sin SMTP. |
| **Grafana (`observability`)** | `GF_SECURITY_ADMIN_USER`, `GF_SECURITY_ADMIN_PASSWORD` | Solo en red `docuflow_monitoring`. |
| **Frontend (`Nginx/SPA`)** | Solo parámetro público `API_PUBLIC_BASE_URL=http://127.0.0.1:8000` | **Cero secretos** ni prefijos `VITE_*` sensibles. |

---

## 4. URLs locales de servicios (loopback-only `127.0.0.1`)

| Servicio | URL local | Notas |
|---|---|---|
| **Frontend Web (SPA)** | `http://127.0.0.1:3000` | Plataforma principal DocuFlow AI |
| **Backend API / Health** | `http://127.0.0.1:8000/health` | API REST `v1.0.0` bajo `/api/v1/*` |
| **Métricas Backend** | `http://127.0.0.1:8000/metrics` | Solo loopback y red `docuflow_monitoring` |
| **n8n (Notificaciones)** | `http://127.0.0.1:5678` | Interfaz de workflows y ejecuciones |
| **Prometheus** | `http://127.0.0.1:9090/targets` | (`9091` si se usó `PROMETHEUS_PORT=9091`) |
| **Grafana** | `http://127.0.0.1:3001` | 3 dashboards aprovisionados automáticamente |
| **Portal Legacy (reservado)** | `http://127.0.0.1:8081` | Componente independiente de Jennifer (`IMP-021`) |

---

## 5. Configuración reproducible de n8n (`IMP-025` · ADR D16)

Los 4 workflows exportables en `automation/n8n/workflows/` no contienen secretos. Para dejarlos operativos en una instalación nueva:

1. Abrir `http://127.0.0.1:5678`, completar el usuario administrador inicial de n8n y crear en **Credentials** exactamente **3 credenciales independientes tipo Header Auth** (Header Name: `Authorization`):
   - `DocuFlow Webhook Ingest Auth (N8N_WEBHOOK_TOKEN)` → `Bearer <N8N_WEBHOOK_TOKEN>`
   - `Resend Email API Auth (RESEND_API_KEY)` → `Bearer <RESEND_API_KEY>`
   - `DocuFlow Backend Callback Auth (N8N_API_TOKEN)` → `Bearer <N8N_API_TOKEN>`
2. Importar, activar el router principal y reiniciar únicamente el servicio `n8n`:
   ```powershell
   docker compose exec n8n n8n import:workflow --separate --input=/workflows
   docker compose exec n8n n8n update:workflow --id=docuflow-router --active=true
   docker compose restart n8n
   ```
3. Verificar en la UI de n8n que los nodos de `docuflow-router` queden enlazados a las 3 credenciales creadas y que los envíos de prueba se dirijan únicamente a `EMAIL_TEST_RECIPIENT`.

---

## 6. Instrucciones de integración UiPath y Portal Legacy para Jennifer (`IMP-021` / `IMP-023`)

### A. Sincronización del repositorio y entorno local
```powershell
git fetch origin
git checkout main
git pull --ff-only origin main
```
- **Portal legacy (`IMP-021`):** entregar en `legacy-portal/` (con `legacy-portal/Dockerfile` exponiendo puerto `8081` y `GET /health`) para acoplarse vía `deploy/docker/compose.legacy-portal.example.yaml` sin editar `compose.yaml`.
- **UiPath Attended (`IMP-023`):** ejecutar **nativamente en Windows** (nunca contenerizado) contra loopback local (`http://127.0.0.1:8000` y `http://127.0.0.1:8081`). Si el backend corriera en otro host autorizado, usar túnel cifrado punto a punto (ej. SSH local port-forwarding `127.0.0.1:8000`) sin exponer `0.0.0.0`.
- **Obligaciones `OBL-05`:** verificar licencia UiPath (`UP-05`), usar `UiPath.WebAPI.Activities` (`HTTP Request`, `UP-08`), asegurar modo Attended, retirar paquetes innecesarios (`GSuite`, `Autossential`) y eliminar rutas `file:///`.

### B. Contrato HTTP verificado (`UiPathBearer` · [rpa-contract.md](../contracts/rpa-contract.md))
1. **Reclamar tarea:** `POST http://127.0.0.1:8000/api/v1/rpa/jobs/claim`
   - Cabeceras: `Authorization: Bearer <UIPATH_API_TOKEN>` y `Idempotency-Key: <UUID-v4 nuevo por sesión>`.
   - Sin cuerpo. Respuestas: `204 No Content` (cola vacía) o `200 OK` con `{jobId, attemptId, leaseUntil, mode, snapshot}` (`expedientCode`, `procedureCode`, `approvedAmountMinor`, `currency`).
2. **Operar en portal legacy (`127.0.0.1:8081`, presupuesto `120 s` dentro del lease de `180 s`):**
   - Si `mode == "REGISTER"`: verificar vigencia de `leaseUntil`, registrar el expediente y capturar `externalCode` + `portalExpedientCode`.
   - Si `mode == "RECONCILE"`: **buscar primero** por `snapshot.expedientCode` en el portal legacy para evitar duplicados; si ya existe, reportar `REGISTERED` con el `externalCode` existente.
3. **Reportar resultado:** `POST http://127.0.0.1:8000/api/v1/rpa/jobs/{jobId}/result`
   - Cabeceras: `Authorization: Bearer <UIPATH_API_TOKEN>`, `Content-Type: application/json`.
   - Éxito (`REGISTERED`): `{"attemptId":"...","outcome":"REGISTERED","confirmation":{"portalExpedientCode":"EXP-...","externalCode":"LEG-...","confirmedAt":"<UTC ISO-8601>","evidenceRef":"..."}}`. Al aceptarse (`200 OK`), el backend transiciona a `REGISTRADO` y encola automáticamente la notificación `WF-03` hacia n8n/Resend.
   - Fallo cierto previo a escritura (`FAILED`) o resultado desconocido/timeout (`UNCERTAIN`): `{"attemptId":"...","outcome":"FAILED|UNCERTAIN","reasonCode":"<CODIGO>"}`.
   - Errores contractuales esperados: `401`/`403` (credencial), `409` (lease expirado, intento obsoleto o `externalCode` duplicado — auditados en `E09`), `422` (`portalExpedientCode` discordante o payload incompleto).

---

## 7. Pendientes reales (sin simular)

1. **`GATE-05` (`IMP-021`, `IMP-023`, `IMP-025`/`IMP-026` parcial):** portal legacy independiente, robot UiPath Attended real para `DF-01`/`DF-02` (`TC-16`/`TC-17`, `OBL-05`), disparo real de `WF-03` (`RpaRegistered`), fallo controlado real n8n/Resend (`TC-20`) y reintento RPA real desde UI.
2. **Cierre formal de `GATE-03`, `GATE-04` y `GATE-06`:**
   - `GATE-03`: prueba Gemini real sobre PDF escaneado (`TC-06`), prompt injection controlado con Gemini real (`TC-11`) y aprobación humana formal.
   - `GATE-04`: evidencia E2E en navegador del ciclo completo de subsanación `OBSERVADO → PRESENTADO` (`revisionNo=2`) + bloqueo UI de aprobación inválida (`TC-14`) y aprobación humana formal.
   - `GATE-06`: evidencia E2E en navegador de `/admin/*` (`TC-21`), verificación de Grafana Dashboard `01` + reconciliación de series tras reinicio en Compose (`TC-22`) y aprobación humana formal.
3. **`GATE-07` (`IMP-031`–`IMP-033`):** suite E2E integral con UiPath/legacy (`IMP-032`), escaneo Trivy/Dependabot, prueba de clon limpio y reinicio/restore en Compose (`TC-23`/`TC-24`), publicación GHCR (`IMP-033`, `OBL-06`) y obligaciones finales D10.
4. **`GATE-08` (`IMP-034`–`IMP-035`):** evaluación experimental D11 de los 8 indicadores (`IMP-034`), refinamiento UX/UI final (Jennifer) y paquete de entrega académica (`IMP-035`, `OBL-07`).
