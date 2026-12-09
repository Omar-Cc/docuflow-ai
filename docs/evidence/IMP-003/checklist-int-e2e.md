# Checklist del segundo entorno INT/E2E (Evaluado — IMP-003.4)

**Fecha de evaluación:** 2026-12-09 (`America/Lima`) · **Evaluador:** `AGY-02 — Frontend & Integration`  
**Fuente de evidencias:** [int-e2e/diagnostico-int-e2e.json](int-e2e/diagnostico-int-e2e.json), [int-e2e/Evidencias_INT_E2E_sanitized.pdf](int-e2e/Evidencias_INT_E2E_sanitized.pdf) y [int-e2e/uipath-preflight/](int-e2e/uipath-preflight/). Informe completo en [aceptacion-int-e2e.md](aceptacion-int-e2e.md).  
**Estados permitidos:** `PASS`, `FAIL`, `NOT VERIFIED`, `BLOCKED`, `NOT APPLICABLE`.

> **Regla de presupuesto de proveedores (D09 / D16):** Los smoke tests reales autorizados de Gemini (`2/2`) y Resend (`1/1` + recepción Gmail) ya superaron verificación en `DEV` ([gemini.md](gemini.md), [resend.md](resend.md)) y no se repitieron en `INT/E2E`.

## 1. Checklist de entorno INT/E2E (`ENV2-01` a `ENV2-10`)

| ID | Requisito | Criterio de aceptación | Estado | Evidencia / Nota |
|---|---|---|---|---|
| **ENV2-01** | Windows y PowerShell | Windows 10/11 64-bit con sesión interactiva y PowerShell operativo | `PASS` | Win 11 Home `10.0.26200.0` (64-bit), PS `5.1.26100.9818`, sesión interactiva activa (JSON + PDF págs. 1–6). |
| **ENV2-02** | RAM y almacenamiento | >= 16 GB RAM (`>= 6 GB libres` al ejecutar stack) y >= 25–30 GB libres en disco | `FAIL` | CPU `14C/20T` y disco `C:` `447.72 GB libres` OK, total RAM `15.63 GB`, pero **RAM libre al momento de la captura = `0.80 GB`** (< 6 GB). **Decisión del responsable:** riesgo operativo no bloqueante aceptado; sin modificaciones a `.wslconfig`, Docker Desktop ni Windows; cerrar manualmente programas innecesarios antes de levantar el stack y comprobar ejecución efectiva en `IMP-007`. |
| **ENV2-03** | Git y acceso al repositorio privado | `git` operativo y clon autenticado de `Omar-Cc/docuflow-ai` | `NOT VERIFIED` | `git 2.47.0` `PASS` (`gh` `MISSING`); sin evidencia de invitación ni `git clone` del repo privado (ejecutado fuera de Git). |
| **ENV2-04** | Docker Desktop, Docker Engine y Compose | `docker version` con servidor Linux activo y `docker compose version` v2 | `PASS` | Docker Desktop `4.48.0`, Engine `28.5.1`, Compose `2.40.2-desktop.1` + `docker run --rm hello-world` real (`amd64`, PDF pág. 1). |
| **ENV2-05** | WSL 2 (si backend WSL 2) | `wsl --status` y distro `docker-desktop` operativos | `NOT VERIFIED` | `wsl.exe` `exitCode=0` sin versión parseada (UTF-16LE); `hypervisorPresent=true` y Docker Linux operativo en Win 11 Home (evidencia indirecta; sin salida directa `wsl --status`). |
| **ENV2-06** | Disponibilidad de puertos | Puertos `3000, 3001, 5678, 8000, 8080, 8081, 9090` en `FREE` | `PASS` | Los 7 puertos previstos están `FREE` (JSON). |
| **ENV2-07** | UiPath (`UP-01` a `UP-10`) | Studio, Assistant, Robot Attended, licencia, extensión, UIAutomation + HTTP y prueba HTML local | `PASS` *(9/10 `PASS`; `UP-08` `NOT VERIFIED`)* | Ejecución real acreditada en Chrome para ambos casos HTML (`UP-10`). `UP-08` (`WebAPI.Activities`) diferido a `IMP-023`. |
| **ENV2-08** | Navegador de escritorio | Chrome o Edge actualizado compatible con extensión UiPath | `PASS` | Chrome `158.0.8127.108` y Edge `158.0.4370.61`; Chrome probado activamente con extensión UiPath. |
| **ENV2-09** | Configuración local `.env` | `.env` presente, ignorado por Git, con variables requeridas en `SET` | `NOT VERIFIED` | `dotenv.exists: false` (ejecutado fuera del repo clonado). Completar antes de `IMP-007`/`IMP-025`. |
| **ENV2-10** | Conectividad externa HTTPS/443 (D16) | `TcpTestSucceeded=True` hacia los 6 destinos externos | `PASS` | `PASS` en `generativelanguage.googleapis.com`, `api.resend.com`, `github.com`, `ghcr.io`, `registry-1.docker.io` y `cloud.uipath.com` (JSON). |

## 2. Checklist detallado de UiPath Attended (`UP-01` a `UP-10`)

| ID | Comprobación | Estado | Evidencia real observada |
|---|---|---|---|
| **UP-01** | Windows y sesión interactiva | `PASS` | Windows 11 Home 64-bit (`10.0.26200.0`) con sesión de usuario activa (JSON + PDF). |
| **UP-02** | UiPath Studio Desktop | `PASS` | `Studio 2027.0.207 STS` (`project.json`: `27.0.207.0`), `Instalación en modo de usuario` (PDF págs. 2, 5, 6). |
| **UP-03** | UiPath Robot y Assistant | `PASS` | UiPath Assistant activo/conectado (PDF pág. 2) y ejecución real del robot en sesión de usuario (`00:00:06` y `00:00:07`, págs. 5–6). |
| **UP-04** | Modo Attended | `PASS` | Ejecución manual local en escritorio sin infraestructura Unattended (`requiresUserInteraction=true`; ajustar `isAttended` en `IMP-023`). |
| **UP-05** | Cuenta y licencia activa | `PASS` | `Standard Trial License` activa (`Proveedor de licencia: Orchestrator`, PDF pág. 2). **Riesgo:** confirmar fecha de expiración antes de `IMP-023`/`IMP-035`. |
| **UP-06** | Extensión Chrome o Edge | `PASS` | `UiPath Browser Automation 2...` habilitada en Chrome (PDF pág. 3) y validada en ejecución real sobre Chrome (págs. 5–6). |
| **UP-07** | Actividades web (`UiPath.UIAutomation.Activities`) | `PASS` | `UiPath.UIAutomation.Activities [26.10.10]` + `UiPath.System.Activities [26.10.2]` ejecutando `NApplicationCard`, `NTypeInto`, `NClick` y `NGetText` con selectores `#expedient-code`, `#confirm`, `#result`. |
| **UP-08** | Actividades HTTP (`UiPath.WebAPI.Activities`) | `NOT VERIFIED` | Caché NuGet local contiene `1.36.0`/`2.5.2`, pero ausente de `project.json` y sin ejecución `HTTP Request` (`liveHttpActivities=NOT_RUN`). Validar al inicio de `IMP-023`. |
| **UP-09** | Workflow local sencillo | `PASS` | `Main.xaml` ejecutado localmente con `ui:LogMessage` (`Info`) y finalización limpia en Studio (PDF págs. 5–6). |
| **UP-10** | Prueba en HTML local sintético (válido e inválido) | `PASS` | Ejecución real UiPath (no manual): TC-RPA-01 validó `CONFIRMADO EXP-SINT-0001` (`PASS`, PDF pág. 5); TC-RPA-02 detectó `CODIGO NO RECONOCIDO` con `Throw` y posterior `PASS` (PDF págs. 5–6). |

[Informe de aceptación INT/E2E](aceptacion-int-e2e.md) · [Índice IMP-003](README.md) · [Matriz PF-01 a PF-26](matriz-preflight.md)
