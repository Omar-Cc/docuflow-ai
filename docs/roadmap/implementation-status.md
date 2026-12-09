# Estado de Implementación y Quality Gates — DocuFlow AI

**Última actualización:** 2026-12-09 (America/Lima)  
**Contrato vigente congelado:** `v1.0.0` ([manifest-v1.0.0.json](../contracts/manifest-v1.0.0.json), 18/18 artefactos verificados por SHA-256)  
**Estados permitidos (§14):** `pendiente` → `listo` → `en curso` → `en revisión` → `integrado` → `verificado` | `bloqueado`

> **Excepción operativa controlada (2026-12-09):** El responsable del proyecto autorizó expresamente iniciar `IMP-004` y preparar el desarrollo aislado de `IMP-005` (backend) e `IMP-006` (frontend) sin esperar la totalidad de las evidencias `INT/E2E` de `IMP-003`. Esta excepción **NO aprueba `GATE-00`** ni cierra `IMP-003`. El roadmap original preservado no ha sido modificado.

---

## 1. Estado de Quality Gates

| Gate | Unidades requeridas | Estado real | Evidencia y bloqueos vigentes |
|---|---|---|---|
| **GATE-00** | IMP-001, IMP-002, IMP-003 | **Pendiente (abierto)** | `IMP-001` cerrada internamente; `IMP-002` diseño congelado `v1.0.0`; `IMP-003` en curso (`Gemini` y `Resend` `PASS` en `DEV`, repositorio privado `Omar-Cc/docuflow-ai` creado y revisión documental PyMuPDF aceptada con obligaciones para GATE-01). Faltan evidencias `INT/E2E` (Docker Engine/Compose, recursos/puertos y UiPath Attended), definición GHCR (diferida a `IMP-007`/`IMP-033`), consumo FE/BE de `v1.0.0` y aprobación humana formal. |
| **GATE-01** | IMP-004, IMP-005, IMP-006, IMP-007 | **Pendiente** | `IMP-004` en cierre bajo excepción controlada; incluye verificación obligatoria del wheel efectivo de PyMuPDF y `THIRD_PARTY_NOTICES.md` en imagen backend (D10). |
| **GATE-02** | IMP-008–IMP-012 | **Pendiente** | Bloqueado por `GATE-01`. |
| **GATE-03** | IMP-013–IMP-018 | **Pendiente** | Requiere `GATE-02` y validación real de los 6 esquemas DOC completos en Gemini (`IMP-014`). |
| **GATE-04** | IMP-019–IMP-020 | **Pendiente** | Requiere `GATE-03`. |
| **GATE-05** | IMP-021–IMP-026 | **Pendiente** | Requiere `GATE-04` y evidencias reales UiPath Attended + n8n/Resend en `INT/E2E`. |
| **GATE-06** | IMP-027–IMP-030 | **Pendiente** | Requiere unidades previas y reconciliación Prometheus/Grafana. |
| **GATE-07** | IMP-031–IMP-033 | **Pendiente** | Requiere suite E2E, hardening y despliegue reproducible/GHCR. |
| **GATE-08** | IMP-034–IMP-035 | **Pendiente** | Requiere evaluación experimental D11 (8 indicadores) y entrega académica. |

---

## 2. Registro de unidades (PH-00 a PH-08)

| ID | Fase | Nombre | Responsable | Estado real | Aceptación documental / Integración / Verificación | Evidencia / Handoff |
|---|---|---|---|---|---|---|
| **IMP-001** | PH-00 | Consolidación del alcance y ADR bloqueantes | Codex (hist.) / Responsable | **en revisión** *(cierre interno documental)* | Aceptación interna D01–D16 cumplida (excepción rúbrica/TXT/nombre Word). Integración Git en commit base `IMP-004`. | [IMP-001.md](../handoffs/IMP-001.md) · [ADR](../architecture/adr/README.md) |
| **IMP-002** | PH-00 | Contratos de dominio, datos e integración | Codex (hist.) / AGY-01 | **en revisión** *(diseño congelado `v1.0.0`)* | `T-IMP-002` PASS estático/lógico, `CA-IMP-002` cumplido, 18 artefactos congelados por SHA-256. Integración Git en commit base `IMP-004`. Verificación con consumidores FE/BE pendiente (`IMP-005`/`IMP-006`). | [IMP-002.md](../handoffs/IMP-002.md) · [manifest-v1.0.0.json](../contracts/manifest-v1.0.0.json) |
| **IMP-003** | PH-00 | Preflight de entorno y credenciales | AGY-02 + Segunda integrante | **en curso** *(parcial — abierto)* | `DEV`: Gemini (`2/2`), Resend (`1/1` + Gmail confirmado), repo privado `Omar-Cc/docuflow-ai` creado, D10 documental aceptado con carry-over a `GATE-01`. Pendiente: `INT/E2E` (Docker + UiPath Attended) y GHCR (diferido a `IMP-007`/`IMP-033`). | [IMP-003/README.md](../evidence/IMP-003/README.md) · [matriz-preflight.md](../evidence/IMP-003/matriz-preflight.md) |
| **IMP-004** | PH-01 | Repositorio, estándares y contexto persistente | AGY-01 | **en revisión** *(excepción controlada)* | Fundación del monorepo, `.env.example`/`.env` reconciliados, `AGENTS.md`/`README.md`, `THIRD_PARTY_NOTICES.md`, tracker, commit base en `main`, clon limpio y worktrees paralelos preparados. Lockfiles/linters de app pendientes de `IMP-005`/`IMP-006`. | [IMP-004.md](../handoffs/IMP-004.md) |
| **IMP-005** | PH-01 | Fundamentos FastAPI, persistencia y auditoría | AGY-01 | **listo** *(desarrollo aislado bajo excepción)* | Rama `feat/imp-005-backend-foundation` y worktree preparados desde base `v1.0.0`. Pendiente autorización de inicio. | [IMP-005](units/PH-01/IMP-005.md) |
| **IMP-006** | PH-01 | Fundamentos frontend y Design System | AGY-02 | **listo** *(desarrollo aislado bajo excepción)* | Rama `feat/imp-006-frontend-foundation` y worktree preparados desde base `v1.0.0`. Pendiente autorización de inicio. | [IMP-006](units/PH-01/IMP-006.md) |
| **IMP-007** | PH-01 | Compose y CI desde el primer incremento | AGY-01 + AGY-02 (`INT/E2E`) | **pendiente** | Depende de base `IMP-004` y manifiestos/lockfiles de `IMP-005`/`IMP-006`; validación Docker en `INT/E2E`. | [IMP-007](units/PH-01/IMP-007.md) |
| **IMP-008** | PH-02 | Autenticación y autorización de backend | AGY-01 | **pendiente** | Depende de `IMP-005`. | [IMP-008](units/PH-02/IMP-008.md) |
| **IMP-009** | PH-02 | Interfaz de autenticación y espacios por rol | AGY-02 | **pendiente** | Depende de `IMP-006`, `IMP-008`. | [IMP-009](units/PH-02/IMP-009.md) |
| **IMP-010** | PH-02 | Catálogo DF-01/DF-02 y expedientes en borrador | AGY-01 | **pendiente** | Depende de `IMP-008`. | [IMP-010](units/PH-02/IMP-010.md) |
| **IMP-011** | PH-02 | Custodia documental, versiones y acceso seguro | AGY-01 | **pendiente** | Depende de `IMP-010`. | [IMP-011](units/PH-02/IMP-011.md) |
| **IMP-012** | PH-02 | Interfaz de ingreso de expedientes y documentos | AGY-02 | **pendiente** | Depende de `IMP-009`, `IMP-010`, `IMP-011`. | [IMP-012](units/PH-02/IMP-012.md) |
| **IMP-013** | PH-03 | Presentación, trabajos IA persistentes y recuperación | AGY-01 | **pendiente** | Depende de `IMP-005`, `IMP-010`, `IMP-011`. | [IMP-013](units/PH-03/IMP-013.md) |
| **IMP-014** | PH-03 | Gemini, extracción híbrida y prompts versionados | AGY-01 | **pendiente** | Depende de `IMP-003`, `IMP-013`. Verifica los 6 esquemas DOC completos. | [IMP-014](units/PH-03/IMP-014.md) |
| **IMP-015** | PH-03 | Motor determinista DF-01 — Reembolsos | AGY-01 | **pendiente** | Depende de `IMP-002`, `IMP-014`. | [IMP-015](units/PH-03/IMP-015.md) |
| **IMP-016** | PH-03 | Motor determinista DF-02 — Adquisiciones | AGY-01 | **pendiente** | Depende de `IMP-002`, `IMP-014`. | [IMP-016](units/PH-03/IMP-016.md) |
| **IMP-017** | PH-03 | Orquestación de validaciones, observaciones y progreso | AGY-01 | **pendiente** | Depende de `IMP-013`–`IMP-016`. | [IMP-017](units/PH-03/IMP-017.md) |
| **IMP-018** | PH-03 | Centro de revisión documental — interfaz de análisis | AGY-02 | **pendiente** | Depende de `IMP-012`, `IMP-017`. | [IMP-018](units/PH-03/IMP-018.md) |
| **IMP-019** | PH-04 | Corrección humana, decisión y subsanación en backend | AGY-01 | **pendiente** | Depende de `IMP-008`, `IMP-017`. Crea tarea RPA atómica (D02). | [IMP-019](units/PH-04/IMP-019.md) |
| **IMP-020** | PH-04 | Interfaz de decisión, subsanación e historial | AGY-02 | **pendiente** | Depende de `IMP-018`, `IMP-019`. | [IMP-020](units/PH-04/IMP-020.md) |
| **IMP-021** | PH-05 | Portal legacy independiente | AGY-01 | **pendiente** | Depende de `IMP-002`, `IMP-007`. | [IMP-021](units/PH-05/IMP-021.md) |
| **IMP-022** | PH-05 | Cola RPA, claim, resultado y reintento | AGY-01 | **pendiente** | Depende de `IMP-019`. | [IMP-022](units/PH-05/IMP-022.md) |
| **IMP-023** | PH-05 | UiPath Attended Robot y reconciliación real | AGY-02 | **pendiente** | Depende de `IMP-003` (`INT/E2E`), `IMP-021`, `IMP-022`. | [IMP-023](units/PH-05/IMP-023.md) |
| **IMP-024** | PH-05 | Despacho durable de notificaciones | AGY-01 | **pendiente** | Depende de `IMP-019`, `IMP-022`. | [IMP-024](units/PH-05/IMP-024.md) |
| **IMP-025** | PH-05 | n8n y notificaciones Resend reales (D16) | AGY-01 + AGY-02 | **pendiente** | Depende de `IMP-003`, `IMP-024`. | [IMP-025](units/PH-05/IMP-025.md) |
| **IMP-026** | PH-05 | Centro de automatización y notificaciones en interfaz | AGY-02 | **pendiente** | Depende de `IMP-020`, `IMP-022`, `IMP-024`. | [IMP-026](units/PH-05/IMP-026.md) |
| **IMP-027** | PH-06 | Administración de usuarios y asignaciones | AGY-01 + AGY-02 | **pendiente** | Depende de `IMP-008`, `IMP-010`. | [IMP-027](units/PH-06/IMP-027.md) |
| **IMP-028** | PH-06 | Dashboard de negocio y filtros | AGY-01 + AGY-02 | **pendiente** | Depende de `IMP-019`, `IMP-022`, `IMP-024`, `IMP-027`. | [IMP-028](units/PH-06/IMP-028.md) |
| **IMP-029** | PH-06 | Instrumentación Prometheus y reconciliación de métricas | AGY-01 | **pendiente** | Depende de `IMP-005`, `IMP-017`, `IMP-022`, `IMP-024`. | [IMP-029](units/PH-06/IMP-029.md) |
| **IMP-030** | PH-06 | Grafana y dashboards aprovisionados | AGY-02 | **pendiente** | Depende de `IMP-007`, `IMP-029`. | [IMP-030](units/PH-06/IMP-030.md) |
| **IMP-031** | PH-07 | Hardening y recuperación del sistema | AGY-01 | **pendiente** | Depende de `IMP-020`, `IMP-023`, `IMP-025`–`IMP-027`, `IMP-029`. | [IMP-031](units/PH-07/IMP-031.md) |
| **IMP-032** | PH-07 | Suite integral E2E y matriz de pruebas | AGY-02 | **pendiente** | Depende de `IMP-020`, `IMP-023`, `IMP-025`–`IMP-028`, `IMP-030`, `IMP-031`. | [IMP-032](units/PH-07/IMP-032.md) |
| **IMP-033** | PH-07 | Despliegue reproducible, CI/CD y GHCR | AGY-01 + AGY-02 | **pendiente** | Depende de `IMP-007`, `IMP-031`, `IMP-032`. | [IMP-033](units/PH-07/IMP-033.md) |
| **IMP-034** | PH-08 | Evaluación experimental de indicadores | AGY-01 + AGY-02 | **pendiente** | Depende de `IMP-032`, `IMP-033`. | [IMP-034](units/PH-08/IMP-034.md) |
| **IMP-035** | PH-08 | Liberación MVP, documentación y demostración | AGY-01 + AGY-02 | **pendiente** | Depende de `IMP-033`, `IMP-034`. | [IMP-035](units/PH-08/IMP-035.md) |

---

## 3. Bloqueos y pendientes activos

| ID | Bloqueo / Pendiente | Impacto | Responsable | Estado |
|---|---|---|---|---|
| **BLK-01** | Evidencias reales de entorno `INT/E2E` (`diagnostico-int-e2e.ps1`, Docker Desktop/Engine/Compose, recursos, puertos, HTTPS) | Cierre de `IMP-003` y `GATE-00`; validación de `IMP-007` | Segunda integrante + AGY-02 | Abierto |
| **BLK-02** | Evidencia real de UiPath Attended (`UP-01`–`UP-10` y fixture HTML local) | Cierre de `IMP-003` y `GATE-00`; habilitación de `IMP-023` | Segunda integrante + AGY-02 | Abierto |
| **BLK-03** | Permisos GHCR (`packages: write` en GitHub Actions) | Publicación diferida a `IMP-007`/`IMP-033` | Responsable del proyecto | Diferido a `IMP-007`/`IMP-033` |
| **BLK-04** | Verificación efectiva del wheel PyMuPDF (`2.2`), `COPYING` y `THIRD_PARTY_NOTICES.md` en imagen backend (D10) | Obligatorio para `GATE-01` antes de cualquier distribución | AGY-01 (`IMP-005`/`IMP-007`) + Responsable | Diferido a `GATE-01` (revisión documental aceptada) |
| **BLK-05** | Verificación de consumo de contratos `v1.0.0` por frontend y backend reales | Cierre del DoD operativo de `IMP-002` | AGY-01 (`IMP-005`) + AGY-02 (`IMP-006`) | Pendiente de implementación |
| **BLK-06** | Evidencia académica externa pendiente de `IMP-001` (rúbrica, TXT ausente e identidad binaria del Word) | Evaluación académica externa (`GATE-08`) | Responsable del proyecto | Excepción interna registrada |
