# Evidencias de Integración Real — DocuFlow AI (Demo Académica Reproducible)

**Fecha:** 2026-12-10 (`America/Lima`) · **Agente:** `AGY-02 — Frontend & Integration`  
**Rama:** `feat/real-system-integration` (desde `origin/main` `b84642b`, con PR #8, PR #9 y PR #10 integrados)  
**Alcance:** Plataforma web completa (`backend`, `frontend`, `n8n`, `prometheus`, `grafana`) en Docker Compose `--profile full`, sin portal legacy ni UiPath (permanecen pendientes de integración real).

---

## 1. Inventario de capturas sanitizadas (0 PII, 0 secretos)

| Archivo | Escenario acreditado (`real`) |
|---|---|
| [01-gemini-processing.png](01-gemini-processing.png) | Procesamiento Gemini real en curso (`EXP-2026-000001`, `EN_PROCESAMIENTO_IA`, polling activo). |
| [02-ai-results-df01.png](02-ai-results-df01.png) | Extracciones IA estructuradas DF-01 (`DOC-R01`, `DOC-R02` PNG multimodal, `DOC-R03`) con anclas de página y visor PDF autenticado sincronizado. |
| [03-validations-df01.png](03-validations-df01.png) | Motor determinista DF-01 (`Corrida vigente READY`, `inputSeq=2`, `8 conformes`, `0 bloqueantes`). |
| [04-human-evaluation.png](04-human-evaluation.png) | Corrección humana inline (`PATCH /api/v1/extractions/{id}` sobre `/requestedAmount`: `360.00 → 350.00` con motivo obligatorio `RN-010`). |
| [05-pending-rpa-registration.png](05-pending-rpa-registration.png) | Aprobación DF-01 confirmada en servidor → estado `PENDIENTE_REGISTRO` con creación atómica de tarea RPA (`D02`). |
| [05b-automation-center-rpa-pending.png](05b-automation-center-rpa-pending.png) | Centro de automatización (`/automation`) mostrando cola real con 2 tareas RPA `PENDING` (`EXP-2026-000001` y `EXP-2026-000002`, sin simulaciones RPA). |
| [06-df02-approved-pending-rpa.png](06-df02-approved-pending-rpa.png) | Recorrido completo DF-02 (`DOC-C01` + `DOC-C02`, tabla de partidas `SKU-TEC-01`, campos `null` preservados, corrección y aprobación → `PENDIENTE_REGISTRO`). |
| [07-business-dashboard.png](07-business-dashboard.png) | Dashboard operativo real (`/dashboard`) con gráfico Recharts y desglose administrativo vs automatización RPA. |
| [08-n8n-workflow-executed.png](08-n8n-workflow-executed.png) | Workflow router n8n (`docuflow-router`) activo y ejecutado con 8/8 nodos verdes (`WF-01` en 681 ms, `WF-02` en 317 ms). |
| [09-notification-accepted.png](09-notification-accepted.png) | Notificaciones `WF-01` (observación) y `WF-02` (rechazo) aceptadas por Resend REST y persistidas vía callback `POST /api/v1/notifications/{id}/result` (`Aceptado por Resend`). |
| [10-prometheus-targets.png](10-prometheus-targets.png) | Prometheus `/targets` con `3/3` targets `UP` (`docuflow-backend`, `docuflow-n8n`, `prometheus`). |
| [11-grafana-app-ai-automation.png](11-grafana-app-ai-automation.png) | Grafana Dashboard `03` (`Aplicación, IA y Automatizaciones`) con series reales de auditoría, SQLite, expedientes, Gemini, cola RPA `PENDING`, notificaciones y tokens. |
| [12-grafana-containers-services.png](12-grafana-containers-services.png) | Grafana Dashboard `02` (`Contenedores y Servicios`) con `3/3` servicios `UP`, tráfico/latencia HTTP backend y métricas reales `n8n_*` corregidas. |

---

## 2. Comandos reproducibles para la demostración académica

```powershell
# 1. Levantar el stack completo (usar archivo .env privado autorizado, nunca versionado)
docker compose --env-file ..\docuflow-ai\.env --profile full up --build -d

# (Si el puerto 9090 del host estuviera ocupado por otra aplicación local:)
# $env:PROMETHEUS_PORT = "9091"; docker compose --env-file ..\docuflow-ai\.env --profile full up --build -d

# 2. Inicializar las 3 cuentas sintéticas de demostración (modo interactivo seguro) y enlazar evaluador por defecto
docker compose exec -it backend python -m app.modules.identity.seed --prompt
docker compose exec backend python -m app.modules.procedures.seed --bind-missing-evaluator

# 3. Importar los 4 workflows n8n exportables sin secretos (tras crear las 3 credenciales Header Auth en n8n)
docker compose exec n8n n8n import:workflow --separate --input=/workflows
docker compose exec n8n n8n update:workflow --id=docuflow-router --active=true
docker compose restart n8n

# 4. Verificar servicios locales (loopback-only)
#    Frontend   : http://127.0.0.1:3000
#    Backend    : http://127.0.0.1:8000/health
#    n8n        : http://127.0.0.1:5678
#    Prometheus : http://127.0.0.1:9090/targets
#    Grafana    : http://127.0.0.1:3001
```

---

## 3. Pendientes reales (sin simular)

- **Portal legacy independiente (`IMP-021`) y Robot UiPath Attended (`IMP-023`):** pendientes de integración real; los expedientes aprobados (`EXP-2026-000001`, `EXP-2026-000002`) permanecen honestamente en `PENDIENTE_REGISTRO` con tareas RPA en `PENDING`.
- **Notificación `WF-03` (`RpaRegistered`):** el workflow está importado y listo, pero no se dispara en el entorno de demostración sin confirmación real de UiPath.
- **Gates (`GATE-03`–`GATE-08`):** no se declaran superados mientras existan integraciones obligatorias o criterios formales pendientes.
