# IMP-003 — Evidencia consolidada y handoff (IMP-003.5)

**Estado de la unidad:** `en curso` (parcial — **NO completada**; **GATE-00 NO superado**).  
**Fecha de actualización:** 2026-12-09 (America/Lima) · **Agente:** `AGY-02 — Frontend & Integration`.  
**Base normativa y contractual vigente:** D01–D16, E01–E09 y A01–A10 ratificados; contratos `v1.0.0` congelados por `AGY-01` en [manifest-v1.0.0.json](../../contracts/manifest-v1.0.0.json) (18/18 SHA-256 verificados) y [handoff IMP-002](../../handoffs/IMP-002.md).

## Índice de evidencias de IMP-003

- [Matriz de preflight reconciliada PF-01 a PF-26](matriz-preflight.md)
- [Evidencia real Gemini 3.1 Flash-Lite (PF-21)](gemini.md) · [attempt-gemini-pdf.json](attempt-gemini-pdf.json) · [attempt-gemini-png.json](attempt-gemini-png.json)
- [Evidencia real Resend Email API (PF-22)](resend.md) · [attempt-resend-real.json](attempt-resend-real.json)
- [Revisión PyMuPDF 2.2 y resolución IMP-003/GATE-00/IMP-004 (PF-25)](pymupdf-d10.md)
- [Checklist segundo entorno INT/E2E y UiPath](checklist-int-e2e.md) · [Script diagnóstico INT/E2E](diagnostico-int-e2e.ps1) · [HTML sintético UiPath](uipath-fixture-local.html)
- [Runner de smoke tests reutilizado](smoke-providers.py)
- [Análisis de impacto D16 en IMP-002 (propiedad de Codex)](revision-imp-002-d16.md)

## Resumen de resultados reales obtenidos en IMP-003.3 (`DEV`)

1. **Conectividad HTTPS/TLSv1.3 (`PF-20`):** `PASS` en `DEV` desde Antigravity (`generativelanguage.googleapis.com` 101 ms, `api.resend.com` 147 ms, `github.com` 204 ms, `ghcr.io` 199 ms). Se confirmó que el bloqueo `WSAEACCES 10013` previo correspondía exclusivamente al sandbox de red de Codex CLI.
2. **Google Gemini API (`PF-21`):** `PASS`. Metadatos `HTTP 200` (`models/gemini-3.1-flash-lite`, versión `3.1-flash-lite-05-2026`, `thinking: true`) y **2 de 2** generaciones sintéticas exitosas con `thinkingLevel=MINIMAL`, Structured Outputs y validación Pydantic v2 (`PDF`: 2,033 ms, 594 tokens; `PNG`: 4,909 ms, 1,129 tokens; `unknown_field=null`).
3. **Resend Email API (`PF-22`):** **`PASS`** en smoke independiente (`HTTP 200`, 302 ms, `id=01a25c17-ec5b-707a-8bf1-9ad15f8ece86`, `idempotency_key=docuflow-imp003-resend-preflight-v1`) con **recepción efectiva confirmada visualmente en Gmail** por el responsable (asunto `DocuFlow AI — Resend Preflight`, remitente `DocuFlow AI <notificaciones@docuflow-ai.omarlab.dev>`). `GET /domains` devolvió `401 restricted_api_key` (`sending_access`); DNS DKIM/SPF/MX presentes. *Nota:* esta evidencia no declara probado el workflow definitivo de n8n (`IMP-025`).
4. **GitHub privado y CLI (`PF-10`, `PF-23`):** `gh 2.92.0` activo (`Omar-Cc`, scopes `gist, read:org, repo, workflow` sin ampliar). Por excepción autorizada en **IMP-003.5**, se creó el repositorio privado vacío **`https://github.com/Omar-Cc/docuflow-ai`** (`visibility=PRIVATE`, `isEmpty=true`) y se vinculó como `origin` (`git remote -v` verificado) **sin commits, sin push y sin invitar colaboradores**. El acceso y clonación por la segunda integrante (`ENV2-03`) permanecen `NOT VERIFIED`.
5. **GHCR (`PF-24`):** `NOT VERIFIED` por excepción autorizada en **IMP-003.5**. Se mantiene `GITHUB_TOKEN` de GitHub Actions con permisos mínimos (`contents: read`, `packages: write`) sin PAT adicionales ni publicación actual; verificación efectiva diferida a **PH-01** y publicación definitiva a **IMP-033**.
6. **PyMuPDF 2.2 (`PF-25`):** revisión documental inicial aceptada bajo D10 en **IMP-003.5**; paquete instalado efectivo, SHA-256, licencia/avisos, `THIRD_PARTY_NOTICES.md` y obligaciones AGPL trasladados como criterio obligatorio a **GATE-01** y previos a cualquier distribución (ver [pymupdf-d10.md](pymupdf-d10.md)).
7. **Protección de secretos, roadmap y manifiesto contractual (`PF-03`, `PF-09`):** `verify_roadmap.py` en `EXIT: 0` y manifiesto `v1.0.0` verificado **18/18 SHA-256** antes y después; `.env` ignorado y fuera de Git; cero secretos regenerados o expuestos.

## Decisiones y excepciones autorizadas registradas (IMP-003.5)

- **Modelo IA:** `gemini-3.1-flash-lite` con `thinkingLevel=MINIMAL` como modelo inicial configurable; no repetir los 2 smokes satisfactorios.
- **Correo:** Resend API como único proveedor; no repetir el smoke satisfactorio ya confirmado en Gmail.
- **Observabilidad opcional:** mantener cAdvisor como componente opcional (`PF-26`).
- **PyMuPDF (D10):** revisión documental inicial de `2.2` aceptada; verificación del artefacto efectivo y obligaciones AGPL exigidas en **GATE-01** y antes de distribuir.
- **GitHub privado:** excepción autorizada para adelantar creación y vinculación `origin` del repositorio privado vacío `Omar-Cc/docuflow-ai` sin push/commits.
- **GHCR:** verificación efectiva de permisos diferida a **PH-01** y publicación definitiva a **IMP-033**.

## Reconciliación de configuración para IMP-004 (vs. `environment-contract.md` v1.0.0)

Contraste de solo lectura contra [environment-contract.md](../../contracts/environment-contract.md) (sin modificar `.env`, `.env.example` ni contratos congelados en esta corrida):

- **25 variables observadas:** 25/25 presentes por nombre en `.env` y `.env.example`.
  - Pendientes de completar/normalizar en `IMP-004`: `JWT_ALGORITHM` (vacía; `HS256` propuesto), `GITHUB_OWNER` (vacía; ya confirmado `Omar-Cc`), `APP_ENV` (`development` vs enum propuesto `local/test/ci`), y limpieza de comentarios residuales repetidos en `.env.example` (sección Resend). `GHCR_USERNAME` y `GHCR_TOKEN` permanecen opcionales y vacías.
- **18 variables contractuales de implementación ausentes de `.env` y `.env.example` (a incorporar en `IMP-004`/`IMP-007`):**
  - **Despacho Backend → n8n (crítico):** `N8N_WEBHOOK_URL` y **`N8N_WEBHOOK_TOKEN`** (**pendientes**). Separación estricta exigida por D05/D07/D16:
    - `N8N_WEBHOOK_TOKEN` *(pendiente)*: secreto para autenticar el despacho saliente **Backend → n8n**.
    - `N8N_API_TOKEN` *(presente en `.env`)*: secreto independiente para callback entrante **n8n → Backend** (`N8nBearer`).
    - `UIPATH_API_TOKEN` *(presente en `.env`)*: secreto independiente para **UiPath → Backend** (`UiPathBearer`).
    - `RESEND_API_KEY` *(presente en `.env`)*: exclusiva del contenedor n8n y del smoke independiente (nunca backend ni frontend).
  - **Persistencia y orígenes (4):** `DATABASE_PATH`, `DOCUMENT_STORAGE_PATH`, `API_PUBLIC_BASE_URL` *(solo frontend público)*, `API_ALLOWED_ORIGINS`.
  - **Presupuestos temporales A07 (12):** `GEMINI_TIMEOUT_SECONDS` (45), `IA_ATTEMPT_SECONDS` (120), `IA_LEASE_SECONDS` (150), `IA_MAX_AUTO_RETRIES` (2), `RPA_ACTION_TIMEOUT_SECONDS` (30), `RPA_ATTEMPT_SECONDS` (120), `RPA_LEASE_SECONDS` (180), `RPA_RESULT_TIMEOUT_SECONDS` (10), `N8N_HTTP_TIMEOUT_SECONDS` (10), `OUTBOX_LEASE_SECONDS` (30), `NOTIFICATION_RESULT_WAIT_SECONDS` (120), `NOTIFICATION_MAX_DISPATCHES` (3).

## Comandos reproducibles

Desde la raíz del proyecto (usando un entorno virtual temporal aislado con `pydantic`, `pillow`, `reportlab` cuando falte `reportlab` en el intérprete del sistema):

```powershell
# Integridad del roadmap
python scripts/verify_roadmap.py

# Sondas locales y de solo lectura (sin consumo de cuota ni envío)
python docs/evidence/IMP-003/smoke-providers.py status
python docs/evidence/IMP-003/smoke-providers.py fixtures
python docs/evidence/IMP-003/smoke-providers.py gemini-metadata
python docs/evidence/IMP-003/smoke-providers.py resend-domains

# Smoke autorizado de Gemini (ya ejecutado 2/2; protegido por marcadores attempt-gemini-*.json)
python docs/evidence/IMP-003/smoke-providers.py gemini --confirm-no-additional-charge

# Smoke autorizado de Resend (ya ejecutado 1/1; protegido por marcador attempt-resend-real.json)
python docs/evidence/IMP-003/smoke-providers.py resend --confirm-no-additional-charge --confirm-authorized-resend-sender-recipient

# Diagnóstico en la computadora de la segunda integrante (INT/E2E)
& ./docs/evidence/IMP-003/diagnostico-int-e2e.ps1
Start-Process (Resolve-Path ./docs/evidence/IMP-003/uipath-fixture-local.html)
```

## Bloqueos restantes y obligaciones diferidas

| Ítem / Bloqueo | IDs afectados | Responsable | Fecha / Hito de resolución | Acción requerida |
|---|---|---|---|---|
| Evidencia real de entorno `INT/E2E` (Docker Desktop/Engine/Compose, RAM/disco, puertos, HTTPS) | PF-01, PF-04–PF-09, PF-13–PF-15, PF-19–PF-20 (`ENV2-01`–`ENV2-10`) | Segunda integrante | **Fecha pendiente de confirmar** (antes de cierre GATE-00) | Ejecutar `diagnostico-int-e2e.ps1` y entregar JSON sanitizado |
| Evidencia real de UiPath Attended (Studio, Robot, Assistant, licencia, extensión, actividades, HTML local) | PF-16–PF-18 (`UP-01`–`UP-10`) | Segunda integrante | **Fecha pendiente de confirmar** (antes de cierre GATE-00) | Ejecutar checklist y prueba en `uipath-fixture-local.html` |
| Acceso y clonación de la segunda integrante al repositorio privado `Omar-Cc/docuflow-ai` | PF-23 (`INT/E2E`), `ENV2-03` | Responsable + Segunda integrante | **Fecha pendiente de confirmar** (al autorizar colaboración / IMP-004) | Invitar colaboradora cuando se autorice y verificar clon limpio |
| Verificación efectiva de permisos GHCR (`GITHUB_TOKEN` con `packages: write`) y publicación | PF-24 | Responsable + `AGY-01` | **Diferido por excepción:** verificación en **PH-01** (`IMP-007`), publicación en **IMP-033** | Validar workflow CI en PH-01 y publicar imágenes privadas en IMP-033 |
| Artefacto instalado efectivo de PyMuPDF, SHA-256, `COPYING` y `THIRD_PARTY_NOTICES.md` | PF-25 | `AGY-01` + Responsable | **Trasladado por decisión:** obligatorio en **GATE-01** (`IMP-004`/`005`/`007`) y previo a distribución | Inspeccionar wheel instalado, conservar avisos AGPL y validar antes de distribuir |
| Reconciliación de 18 variables nuevas (incluida `N8N_WEBHOOK_TOKEN`) en `.env.example` / `.env` | Config | `AGY-01` / `AGY-02` | **IMP-004** / **IMP-007** | Alinear plantillas con `environment-contract.md` `v1.0.0` |

## Handoff para recepción de evidencias de la segunda integrante (`INT/E2E`)

- **Ya cerrado en `DEV` (NO repetir):**
  - Gemini (`PF-21`): `PASS` (`2/2` generaciones sintéticas `gemini-3.1-flash-lite` + `MINIMAL`).
  - Resend (`PF-22`): `PASS` en smoke independiente (`1/1` envío + recepción visual confirmada en Gmail). Workflow definitivo n8n (`IMP-025`) sigue pendiente.
  - Repositorio privado GitHub (`PF-23` en `DEV`): `PASS` (`https://github.com/Omar-Cc/docuflow-ai`, `PRIVATE`, vacío, vinculado como `origin`, sin commits ni push).
- **Paquete listo para que la segunda integrante ejecute y devuelva:**
  1. `docs/evidence/IMP-003/diagnostico-int-e2e.json` generado por `& ./docs/evidence/IMP-003/diagnostico-int-e2e.ps1` (sin secretos ni datos personales).
  2. Confirmación sanitizada de `UP-04` (Attended), `UP-05` (tipo y estado de licencia), `UP-06` (extensión Chrome/Edge habilitada), `UP-09` (workflow local) y `UP-10` (lectura de `CONFIRMADO EXP-SINT-0001` y `CODIGO NO RECONOCIDO` en `uipath-fixture-local.html`).
  3. Confirmación de acceso/clon al repositorio privado `Omar-Cc/docuflow-ai` (`ENV2-03`) una vez autorizada la invitación.
- **Condiciones restantes para GATE-00:** (1) incorporar y verificar evidencias reales de `INT/E2E` (`ENV2-01`–`ENV2-10` y `UP-01`–`UP-10`) o registrar bloqueo explícito con fecha confirmada de resolución; (2) confirmar fechas de resolución pendientes; (3) revisión y aprobación formal de **GATE-00** por el responsable humano y revisor técnico antes de abrir PH-01 (`IMP-004`).

## Evaluación actualizada de T-IMP-003, CA-IMP-003 y Definition of Done (IMP-003.5)

- **T-IMP-003 (Smoke real independiente por servicio):** **Parcial.** Gemini (`2/2`), Resend (`1/1` + Gmail) y provisión del repo privado (`DEV`) completados; faltan evidencias reales de Docker Engine, UiPath Attended y acceso al repo en `INT/E2E`. *(Workflow definitivo n8n pertenece a IMP-025).*
- **CA-IMP-003 (Prueba real o bloqueo explícito con fecha de resolución; licencia PyMuPDF revisada):** **Parcial / Pendiente.** Revisión documental inicial de PyMuPDF `2.2` aceptada (efectivo en GATE-01) y GHCR diferido a PH-01/IMP-033; faltan las evidencias reales de `INT/E2E` o fechas confirmadas de resolución para los pendientes abiertos.
- **Definition of Done:** **Pendiente.** Ninguna integración etiquetada como exitosa por mocks; faltan resultados de la segunda integrante, aprobación humana de cierre de IMP-003/GATE-00 y registro de SHA/PR cuando se autorice la integración Git en IMP-004. **GATE-00 permanece abierto.**
