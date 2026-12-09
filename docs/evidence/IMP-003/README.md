# IMP-003 — Evidencia consolidada y handoff (IMP-003.4)

**Estado de la unidad:** `en revisión` *(**aceptación condicionada autorizada por el responsable el 2026-12-09**; no convierte `FAIL`/`NOT VERIFIED` en `PASS`)* · **GATE-00:** **avance condicionado autorizado hacia `PH-01`** *(no constituye `PASS` incondicional ni DoD completo)*.  
**Fecha de actualización:** 2026-12-09 (`America/Lima`) · **Evaluación `INT/E2E`:** `AGY-02 — Frontend & Integration` · **Integración y registro de aceptación:** `AGY-01 — Backend & Architecture`.  
**Base normativa y contractual vigente:** D01–D16 (incluido D16 Resend formalizado), E01–E09 y A01–A10 ratificados; contratos `v1.0.0` congelados en [manifest-v1.0.0.json](../../contracts/manifest-v1.0.0.json) (18/18 SHA-256 verificados); fundación `IMP-004` integrada en `origin/main` (`c92b060`) bajo excepción controlada ([handoff IMP-004](../../handoffs/IMP-004.md)).

## Índice de evidencias de IMP-003

- [Informe de aceptación INT/E2E y preparación de GATE-00](aceptacion-int-e2e.md)
- [Matriz de preflight reconciliada PF-01 a PF-26](matriz-preflight.md)
- [Checklist evaluado del segundo entorno INT/E2E y UiPath](checklist-int-e2e.md)
- **Evidencias sanitizadas `INT/E2E` incorporadas:** [int-e2e/diagnostico-int-e2e.json](int-e2e/diagnostico-int-e2e.json) · [int-e2e/Evidencias_INT_E2E_sanitized.pdf](int-e2e/Evidencias_INT_E2E_sanitized.pdf) · [int-e2e/uipath-preflight/Main.xaml](int-e2e/uipath-preflight/Main.xaml) · [project.json](int-e2e/uipath-preflight/project.json) · [project.uiproj](int-e2e/uipath-preflight/project.uiproj) · [entry-points.json](int-e2e/uipath-preflight/entry-points.json) · `.objects/` *(28 archivos de metadatos sanitizados, excluyendo `.images/`)*
- **Evidencias reales de proveedores (`DEV`, preservadas sin repetir):**
  - [Google Gemini 3.1 Flash-Lite (PF-21 — PASS)](gemini.md) · [attempt-gemini-pdf.json](attempt-gemini-pdf.json) · [attempt-gemini-png.json](attempt-gemini-png.json)
  - [Resend Email API (PF-22 — PASS + recepción Gmail confirmada)](resend.md) · [attempt-resend-real.json](attempt-resend-real.json)
- [Revisión PyMuPDF 2.2 y obligaciones GATE-01 (PF-25)](pymupdf-d10.md)
- Herramientas de diagnóstico y fixtures: [smoke-providers.py](smoke-providers.py) · [diagnostico-int-e2e.ps1](diagnostico-int-e2e.ps1) · [uipath-fixture-local.html](uipath-fixture-local.html)
- Referencia histórica IMP-002.1/D16: [revision-imp-002-d16.md](revision-imp-002-d16.md)

## Resumen consolidado de resultados reales (`DEV` + `INT/E2E`)

1. **Google Gemini API (`PF-21` — `PASS`):** `gemini-3.1-flash-lite` (`3.1-flash-lite-05-2026`), `thinkingLevel=MINIMAL`, 2/2 generaciones sintéticas (`PDF` 2,033 ms / 594 tok; `PNG` 4,909 ms / 1,129 tok), Structured Outputs y Pydantic `PASS_SYNTHETIC` (`unknown_field=null`). Sin repetir.
2. **Resend Email API (`PF-22` — `PASS` en smoke independiente):** D16 formalizado; 1/1 POST real aceptado (`HTTP 200`, 302 ms, `id=01a25c17-ec5b-707a-8bf1-9ad15f8ece86`, clave de idempotencia estable, permiso `sending_access`) + **recepción efectiva confirmada en Gmail** por el responsable. Workflow n8n definitivo sigue reservado para `IMP-025`. Sin repetir.
3. **Docker Desktop / Engine / Compose en `INT/E2E` (`PF-13`, `PF-14`, `ENV2-04` — `PASS`):** Docker Desktop `4.48.0.207573`, Engine `28.5.1`, Compose `2.40.2-desktop.1` y ejecución real de `docker run --rm hello-world` (`amd64`) verificados; los 7 puertos de §16 libres (`ENV2-06`) y los 6 destinos HTTPS/443 alcanzables (`ENV2-10`).
4. **UiPath Attended en `INT/E2E` (`PF-16`–`PF-18`, `UP-01`–`UP-07`, `UP-09`, `UP-10` — `PASS`):** `Studio 2027.0.207 STS` (modo usuario), UiPath Assistant conectado, `Standard Trial License` activa, extensión `UiPath Browser Automation` en Chrome, `UiPath.UIAutomation.Activities [26.10.10]`, selectores reales (`#expedient-code`, `#confirm`, `#result`) y **ejecución real acreditada** para `CONFIRMADO EXP-SINT-0001` (`00:00:06`) y `CODIGO NO RECONOCIDO` (`00:00:07`).
5. **Repositorio privado GitHub (`PF-23`):** `https://github.com/Omar-Cc/docuflow-ai` (`PRIVATE`) operativo con commit base `c92b060` en `origin/main`. Pendiente invitación y clonación en `INT/E2E` (`ENV2-03`).
6. **Excepciones autorizadas vigentes:** `PF-24` (GHCR `GITHUB_TOKEN` con `packages: write`) diferida a **PH-01 (`IMP-007`)** / **IMP-033**; `PF-25` (`PyMuPDF 2.2` documental D10 aceptada) con verificación efectiva del wheel, SHA-256, `COPYING` y `THIRD_PARTY_NOTICES.md` trasladada a **GATE-01**; `PF-26` (cAdvisor) opcional; reconciliación `.env`/`.env.example` (incluida `N8N_WEBHOOK_TOKEN`) ya resuelta en `IMP-004`.

## Pendientes trasladados a hitos obligatorios (aceptación condicionada)

| Ítem / Obligación | IDs | Naturaleza | Hito obligatorio | Responsable |
|---|---|---|---|---|
| Autorizar y gestionar acceso GitHub de la segunda integrante, verificar clonación real (`git clone`) y preparar configuración local segura | `PF-23` (`INT/E2E`), `ENV2-03`, `ENV2-09` (`NOT VERIFIED`) | Integración | **Antes de `IMP-007`** | Responsable + Segunda integrante |
| Conservar `ENV2-02` (`0.80 GB` libres al momento de la captura) como riesgo operativo no bloqueante aceptado; cerrar manualmente apps innecesarias y comprobar ejecución efectiva del stack Docker Compose real **sin modificar `.wslconfig`, Docker Desktop ni Windows** | `PF-05`, `ENV2-02` (`FAIL` histórico aceptado) | Riesgo operativo / Docker | **`IMP-007`** | Segunda integrante + `AGY-02` |
| Confirmar versión WSL, corregir detección user-mode de UiPath y lectura UTF-16LE en `diagnostico-int-e2e.ps1` cuando corresponda, configurar `.env` seguro en `INT/E2E` y verificar permisos GHCR | `PF-08`, `ENV2-05`, `ENV2-09`, `PF-24` (`NOT VERIFIED`) | Integración / CI | **`IMP-007`** | Segunda integrante + Responsable + `AGY-01`/`AGY-02` |
| Inspeccionar artefacto efectivo de PyMuPDF (`2.2`), completar obligaciones/avisos D10 (`COPYING`, `THIRD_PARTY_NOTICES.md`) antes de distribuir, completar lockfiles/linters de `IMP-004` y verificar consumo efectivo de contratos `v1.0.0` por backend y frontend | `PF-25` (`NOT VERIFIED` — D10) | **GATE-01** | **`GATE-01`** | `AGY-01` + `AGY-02` + Responsable |
| Confirmar vigencia/condiciones de `Standard Trial License` UiPath, resolver `UP-08` con prueba real `HTTP Request`, reconciliar `isAttended=false`, eliminar `GSuite`/`Autossential`, sustituir `file:///` por configuración portable y conservar casos válido e inválido reproducibles | `PF-17`, `UP-04`, `UP-05`, `UP-08` (`NOT VERIFIED`) | Integración RPA | **Antes y durante `IMP-023`** | Segunda integrante + `AGY-02` |
| Publicación definitiva de imágenes en GHCR | `PF-24` (`NOT VERIFIED`) | Release / CI-CD | **`IMP-033`** | Responsable + `AGY-01` |

## Evaluación de cierre (`IMP-003` y avance condicionado de `GATE-00`)

- **Resultados reales preservados:** `ENV2`: `6 PASS`, `1 FAIL` (`ENV2-02` histórico aceptado sin cambios de memoria/WSL), `3 NOT VERIFIED`; `UP`: `9 PASS`, `1 NOT VERIFIED` (`UP-08`); Docker real operativo; UiPath válido e inválido acreditados; Gemini `PASS`; Resend `PASS` + Gmail confirmado; GitHub privado operativo en `DEV`.
- **`T-IMP-003`:** **Superado en el núcleo crítico P0**; los ítems `FAIL`/`NOT VERIFIED` se mantienen explícitamente abiertos en sus hitos asignados.
- **`CA-IMP-003`:** **Aceptación condicionada autorizada por el responsable (2026-12-09)** con obligaciones trasladadas a `antes de IMP-007`, `IMP-007`, `GATE-01`, `IMP-023` e `IMP-033`.
- **`Definition of Done`:** **Parcial / condicionado** (evidencias sanitizadas integradas en Git sin marcar integración por mocks; no se declara DoD completo mientras existan verificaciones trasladadas pendientes).
- **`GATE-00`:** **Avance condicionado autorizado hacia `PH-01`** (`IMP-005` e `IMP-006` en paralelo). **No es un `PASS` incondicional de `GATE-00`.**
