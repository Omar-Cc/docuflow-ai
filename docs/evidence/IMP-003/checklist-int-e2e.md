# Checklist del segundo entorno INT/E2E

**Estado global: `NOT VERIFIED` (pendiente de evidencia real ejecutada en la computadora de la segunda integrante).** El responsable declara UiPath Studio Desktop disponible en ese equipo. No se declara `PASS` en ningún ítem hasta recibir evidencia sanitizada de dicha computadora.

> **Regla de presupuesto de proveedores (D09 / D16):** Los smoke tests reales autorizados de Gemini (`2/2`) y Resend (`1/1`) ya fueron ejecutados y registrados con éxito en `DEV` ([gemini.md](gemini.md), [resend.md](resend.md)). En `INT/E2E` **NO repetir** generaciones Gemini ni envíos POST a Resend; comprobar únicamente conectividad TCP/HTTPS:443 y presencia de `.env`.

## 1. Checklist de entorno INT/E2E (`ENV2-01` a `ENV2-10`)

| ID | Requisito | Criterio de aceptación | Estado |
|---|---|---|---|
| ENV2-01 | Windows y PowerShell | Windows 10/11 64-bit con sesión interactiva de usuario (`console`) y PowerShell operativo | `NOT VERIFIED` |
| ENV2-02 | RAM y almacenamiento | >= 16 GB RAM (>= 6 GB libres al ejecutar stack) y >= 25–30 GB libres en disco para Docker + imágenes | `NOT VERIFIED` |
| ENV2-03 | Git y acceso al repositorio privado | `git` operativo y clon autenticado del repositorio privado (sin exponer tokens) | `NOT VERIFIED` |
| ENV2-04 | Docker Desktop, Docker Engine y Compose | `docker info` / `docker version` con servidor Linux activo y `docker compose version` v2 | `NOT VERIFIED` |
| ENV2-05 | WSL 2 (si backend WSL 2) | `wsl --status` y distro `docker-desktop` operativos cuando Docker Desktop use WSL 2 | `NOT VERIFIED` |
| ENV2-06 | Disponibilidad de puertos | Puertos `3000`, `3001`, `5678`, `8000`, `8080`, `8081` y `9090` en estado `FREE` y fuera de exclusiones Windows | `NOT VERIFIED` |
| ENV2-07 | UiPath (`UP-01` a `UP-10`) | Studio Desktop, Assistant, Robot Attended, licencia vigente, extensión navegador, UIAutomation + HTTP y prueba HTML local | `NOT VERIFIED` |
| ENV2-08 | Navegador de escritorio | Google Chrome o Microsoft Edge actualizado compatible con la extensión de UiPath | `NOT VERIFIED` |
| ENV2-09 | Configuración local `.env` | `.env` presente, ignorado por Git, con variables requeridas en `SET` (sin imprimir valores) | `NOT VERIFIED` |
| ENV2-10 | Conectividad externa HTTPS/443 (D16) | `TcpTestSucceeded=True` hacia `generativelanguage.googleapis.com`, `api.resend.com`, `github.com`, `ghcr.io`, `registry-1.docker.io` y `cloud.uipath.com` *(sin repetir envíos Resend ni generaciones Gemini)* | `NOT VERIFIED` |

## 2. Checklist detallado de UiPath Attended (`UP-01` a `UP-10`)

| ID | Comprobación | Cómo verificar | Estado |
|---|---|---|---|
| UP-01 | Windows y sesión interactiva | Confirmar sesión de consola activa en Windows 10/11 64-bit | `NOT VERIFIED` |
| UP-02 | UiPath Studio Desktop | Verificar binario y versión exacta desde *Studio → Help* (sin mostrar licencia/correos) | `NOT VERIFIED` |
| UP-03 | UiPath Robot y Assistant | Verificar `UiPath.Assistant.exe` y `UiRobot.exe` disponibles en sesión de usuario | `NOT VERIFIED` |
| UP-04 | Modo Attended | Confirmar ejecución manual local sin requerir UiPath Orchestrator ni licencia Unattended | `NOT VERIFIED` |
| UP-05 | Cuenta y licencia activa | Registrar solo tipo de licencia (Community/Academic/Developer) y estado `Active` | `NOT VERIFIED` |
| UP-06 | Extensión Chrome o Edge | Instalar desde *Studio → Home → Tools → UiPath Extensions* y confirmar habilitada en `chrome://extensions` o `edge://extensions` | `NOT VERIFIED` |
| UP-07 | Actividades web (`UiPath.UIAutomation.Activities`) | Comprobar disponibilidad en *Manage Packages* (`Use Application/Browser`, `Type Into`, `Click`, `Get Text`) | `NOT VERIFIED` |
| UP-08 | Actividades HTTP (`UiPath.WebAPI.Activities`) | Comprobar disponibilidad de `HTTP Request` para consumo de `/api/v1/rpa/jobs/*` | `NOT VERIFIED` |
| UP-09 | Workflow local sencillo | Ejecutar flujo mínimo (`Log Message`) desde Studio/Assistant con estado `Success` | `NOT VERIFIED` |
| UP-10 | Prueba en HTML local sintético | Abrir [uipath-fixture-local.html](uipath-fixture-local.html): escribir `EXP-SINT-0001` en `#expedient-code`, pulsar `#confirm` y leer `CONFIRMADO EXP-SINT-0001` en `#result`; probar un código inválido y leer `CODIGO NO RECONOCIDO` | `NOT VERIFIED` |

## 3. Instrucciones reproducibles para la segunda integrante

Desde la raíz del proyecto clonado, en PowerShell (con Docker Desktop iniciado si desea validar `dockerEngine` en la misma corrida):

```powershell
# 1. Ejecutar diagnóstico sanitizado de solo lectura (genera diagnostico-int-e2e.json sin secretos)
& ./docs/evidence/IMP-003/diagnostico-int-e2e.ps1

# 2. Abrir la página sintética local para la prueba UP-10 de UiPath
Start-Process (Resolve-Path ./docs/evidence/IMP-003/uipath-fixture-local.html)
```

Entregar al equipo:
1. El archivo `docs/evidence/IMP-003/diagnostico-int-e2e.json` generado (verificar que no incluya nombres personales ni secretos).
2. Confirmación sanitizada de `UP-04` (modo Attended), `UP-05` (tipo y estado de licencia), `UP-06` (extensión habilitada), `UP-09` (workflow local) y `UP-10` (lectura de `CONFIRMADO EXP-SINT-0001` y `CODIGO NO RECONOCIDO`).
3. Confirmación de clon/acceso al repositorio privado GitHub (`ENV2-03`).

[Índice de evidencias IMP-003](README.md) · [Matriz PF-01 a PF-26](matriz-preflight.md)
