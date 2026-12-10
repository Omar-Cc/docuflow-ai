# Estado de Implementación y Quality Gates — DocuFlow AI

**Última actualización:** 2026-12-09 (America/Lima)  
**Contrato vigente congelado:** `v1.0.0` ([manifest-v1.0.0.json](../contracts/manifest-v1.0.0.json), 18/18 artefactos verificados por SHA-256)  
**Estados permitidos (§14):** `pendiente` → `listo` → `en curso` → `en revisión` → `integrado` → `verificado` | `bloqueado`

> **Autorización de avance condicionado (2026-12-09):** Tras revisar las evidencias `INT/E2E` sanitizadas (`IMP-003.4`), el responsable autorizó expresamente: (1) la **aceptación condicionada de `IMP-003`**, (2) el **avance condicionado de `GATE-00` hacia `PH-01`**, y (3) el **inicio en paralelo de `IMP-005` (`AGY-01`) e `IMP-006` (`AGY-02`)**. Esta autorización **NO convierte criterios `FAIL`, `NOT VERIFIED` o `BLOCKED` en `PASS`**, ni constituye un `PASS` incondicional de `GATE-00` ni un `Definition of Done` completo.  
> **Decisión definitiva sobre RAM en `INT/E2E` (`ENV2-02`):** Se conserva el `FAIL` histórico (`0.80 GB` libres al momento de la captura) como riesgo operativo no bloqueante aceptado. **No se autoriza crear/modificar `.wslconfig`, cambiar Docker Desktop, modificar Windows ni optimizar RAM.** Estrategia única: cerrar manualmente programas innecesarios antes de levantar el stack y la demostración; comprobar ejecución efectiva en `IMP-007` sin cambios de memoria.
> **Decisión operativa sobre refinamiento UX/UI (2026-12-09 · `IMP-007.1`):** El responsable decidió: (1) completar primero todas las funcionalidades del MVP antes de intervenir estéticamente; (2) posponer el refinamiento UX/UI integral y ejecutarlo antes de las pruebas finales de aceptación y release (sin iniciar `IMP-006.1` ni rediseñar el frontend ahora); (3) mantener lenguaje empresarial comprensible en todas las nuevas pantallas; y (4) conservar el Design System existente (*Archival Precision*) como base operativa. No modifica el roadmap histórico ni los contratos `v1.0.0`.

---

## 1. Estado de Quality Gates

| Gate | Unidades requeridas | Estado real | Evidencia y obligaciones trasladadas |
|---|---|---|---|
| **GATE-00** | IMP-001, IMP-002, IMP-003 | **Avance condicionado autorizado** *(NO `PASS` incondicional; ítems `INT/E2E` de PH-01 resueltos en `IMP-007.2`)* | `IMP-001` cerrada internamente (D01–D16; excepciones académicas documentales vigentes); `IMP-002` congelada `v1.0.0` (18/18 SHA-256); `IMP-003` con **aceptación condicionada**: `ENV2-03` (`PASS` clon real), `ENV2-05` (`PASS` WSL `2.6.1.0`), `ENV2-09` (`PASS` `.env` sintético local en `IMP-007`; `.env` real de integraciones pendiente en `PH-05`), `PF-23` (`PASS` `DEV` + `INT/E2E`), `PF-25` (verificación técnica Win+Linux + aprobación humana D10 registrada). Pendientes abiertos trasladados: `ENV2-02` (riesgo histórico aceptado), `UP-05`/`UP-08` (`IMP-023`), `PF-24` escritura GHCR (`IMP-033`), obligaciones finales de distribución/licencia (`GATE-07`/`IMP-033`/`IMP-035`) y excepciones documentales de `IMP-001` (`GATE-08`). |
| **GATE-01** | IMP-004, IMP-005, IMP-006, IMP-007 | **Cerrado formalmente (`PASS`)** | PR #1 fusionado en `main` (`755e68c63b71f17159b1d3ea3126abea29c37d4c`, CI `4/4 PASS` en `run 48442587158`), `INT/E2E` real (`15/15 PASS`, `docs/evidence/IMP-007/`), clon limpio + lockfiles, migración inicial 22 tablas, `/health`, build y aprobación humana expresa de D10 registrados. Habilita el inicio de `PH-02` (`IMP-008`). |
| **GATE-02** | IMP-008–IMP-012 | **Pendiente** *(habilitado tras cierre de `GATE-01`)* | Desbloqueado por cierre formal de `GATE-01`; siguiente unidad: `IMP-008` (`AGY-01`). |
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
| **IMP-001** | PH-00 | Consolidación del alcance y ADR bloqueantes | Codex (hist.) / Responsable | **integrado** *(cierre interno documental)* | Aceptación interna D01–D16 cumplida (excepción rúbrica/TXT/nombre Word). Integrado en `origin/main` (`c92b060`). | [IMP-001.md](../handoffs/IMP-001.md) · [ADR](../architecture/adr/README.md) |
| **IMP-002** | PH-00 | Contratos de dominio, datos e integración | Codex (hist.) / AGY-01 | **integrado** *(diseño congelado `v1.0.0`; DoD operativo pendiente)* | `T-IMP-002` PASS estático/lógico, `CA-IMP-002` cumplido, 18 artefactos congelados integrados en `origin/main` (`c92b060`). Verificación con consumidores FE/BE pendiente (`GATE-01` / `IMP-005` / `IMP-006`). | [IMP-002.md](../handoffs/IMP-002.md) · [manifest-v1.0.0.json](../contracts/manifest-v1.0.0.json) |
| **IMP-003** | PH-00 | Preflight de entorno y credenciales | AGY-02 + Segunda integrante + AGY-01 (integración) | **en revisión** *(aceptación condicionada autorizada)* | `DEV`: Gemini (`2/2`), Resend (`1/1` + Gmail), repo privado operativo. `INT/E2E` (`IMP-003.4`): `ENV2` `6 PASS / 1 FAIL / 3 NOT VERIFIED`, `UP` `9 PASS / 1 NOT VERIFIED`, Docker real y UiPath válido/inválido acreditados. Evidencias sanitizadas integradas en `main`; `FAIL`/`NOT VERIFIED` preservados y trasladados a hitos obligatorios (§3). | [IMP-003/README.md](../evidence/IMP-003/README.md) · [aceptacion-int-e2e.md](../evidence/IMP-003/aceptacion-int-e2e.md) · [matriz-preflight.md](../evidence/IMP-003/matriz-preflight.md) |
| **IMP-004** | PH-01 | Repositorio, estándares y contexto persistente | AGY-01 | **verificado** | Fundación integrada en `origin/main` (`c92b060`/`c5a68cd`); clon limpio real (`INT/E2E`), lockfiles (`uv.lock`, `pnpm-lock.yaml`) y linters reales verificados e integrados en `main` (PR #1 `755e68c`). `T-IMP-004`, `CA-IMP-004` y DoD cumplidos. | [IMP-004.md](../handoffs/IMP-004.md) |
| **IMP-005** | PH-01 | Fundamentos FastAPI, persistencia y auditoría | AGY-01 | **verificado** | Integrado en `main` (PR #1 `755e68c`, desde `4c7fa92`): 22 tablas Alembic (`0001_initial_schema`), `GET /health`, RN-020, `42/42` Pytest, Ruff, `uv.lock`, PyMuPDF 2.2 Win+Linux verificados en `DEV`, CI e `INT/E2E`. `T-IMP-005`, `CA-IMP-005` y DoD cumplidos. | [IMP-005.md](../handoffs/IMP-005.md) |
| **IMP-006** | PH-01 | Fundamentos frontend y Design System | AGY-02 | **verificado** | Integrado en `main` (PR #1 `755e68c`, desde `d4e5440`): React/Vite/TS, Design System, cliente OpenAPI `v1.0.0`, PDF worker local, `19/19` Vitest, ESLint/Prettier/typecheck/build verificados en `DEV`, CI e `INT/E2E` + capturas. `T-IMP-006`, `CA-IMP-006` y DoD cumplidos. | [IMP-006.md](../handoffs/IMP-006.md) |
| **IMP-007** | PH-01 | Compose y CI desde el primer incremento | AGY-01 + AGY-02 (`INT/E2E`) | **verificado** | Integrado en `main` (PR #1 `755e68c`): Dockerfiles multietapa (`deploy/docker/`), `compose.yaml` loopback-only, `.github/workflows/ci.yml` (`4/4 PASS`), smoke `DEV`, validación real `INT/E2E` (`15/15 PASS`) y aprobación humana D10. `T-IMP-007`, `CA-IMP-007` y DoD cumplidos. | [IMP-007.md](../handoffs/IMP-007.md) · [Evidencias INT/E2E](../evidence/IMP-007/README.md) |
| **IMP-008** | PH-02 | Autenticación y autorización de backend | AGY-01 | **en revisión** | PR #3 abierto (`feat/imp-008-backend-auth` → `main`, `8dba4a6`, CI `4/4 PASS` en `run 48446231863`): DocuIdentity (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`, Argon2id, JWT HS256 15 min, RBAC/ownership, identidades técnicas aisladas, seed idempotente 3 cuentas), `71/71` Pytest, Ruff, Alembic `0` drift y smoke HTTP real `13/13`. Pendiente aprobación humana y merge a `main`. | [IMP-008.md](../handoffs/IMP-008.md) · [PR #3](https://github.com/Omar-Cc/docuflow-ai/pull/3) |
| **IMP-009** | PH-02 | Interfaz de autenticación y espacios por rol | AGY-02 | **pendiente** | Depende de `IMP-006`, `IMP-008`. | [IMP-009](units/PH-02/IMP-009.md) |
| **IMP-010** | PH-02 | Catálogo DF-01/DF-02 y expedientes en borrador | AGY-01 | **pendiente** | Depende de `IMP-008`. | [IMP-010](units/PH-02/IMP-010.md) |
| **IMP-011** | PH-02 | Custodia documental, versiones y acceso seguro | AGY-01 | **pendiente** | Depende de `IMP-010`. | [IMP-011](units/PH-02/IMP-011.md) |
| **IMP-012** | PH-02 | Interfaz de ingreso de expedientes y documentos | AGY-02 | **pendiente** | Depende de `IMP-009`, `IMP-010`, `IMP-011`. Incluye verificación de navegación de detalle de expediente por UUID (`IMP-007.3` obs. 1). | [IMP-012](units/PH-02/IMP-012.md) |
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

## 3. Obligaciones trasladadas, riesgos aceptados y bloqueos activos

| ID | Obligación / Condición pendiente | Hito obligatorio | Responsable | Estado |
|---|---|---|---|---|
| **OBL-01** | Acceso GitHub de la segunda integrante, clonación real del repositorio privado (`ENV2-03`, `PF-23`) y configuración local segura | **`IMP-007` (`INT/E2E`)** | Responsable + Segunda integrante | **Verificado** (`INT-01`, clon real en `C:\Proyectos\docuflow-ai`, `19b725e`) |
| **OBL-02** | Versión WSL (`ENV2-05`: `2.6.1.0`), Docker Compose real en `INT/E2E` (`INT-05`–`INT-15`), `.env` sintético local protegido (`ENV2-09`) y revisión documental/API de permisos GHCR (`PF-24`). *Nota:* `.env` con credenciales reales de integraciones externas queda pendiente para `PH-03`/`PH-05` (`IMP-014`/`IMP-023`/`IMP-025`). | **`IMP-007` / `PH-05`** | Segunda integrante + Responsable + `AGY-01`/`AGY-02` | **Verificado para alcance sintético PH-01** *(credenciales reales de integraciones pendientes en `PH-03`/`PH-05`)* |
| **OBL-03** | **Riesgo operativo aceptado (`ENV2-02` = `FAIL` histórico, `0.80 GB` en preflight / `0.86 GB` al inicio de `IMP-007.2`):** no modificar `.wslconfig`, Docker Desktop ni Windows; estrategia única: cerrar manualmente programas innecesarios. Stack Docker Compose verificado satisfactoriamente en `IMP-007.2` (`67.2 s`) sin optimizaciones de memoria. | **`IMP-007` y demostración** *(riesgo aceptado)* | Segunda integrante + `AGY-02` | **Riesgo aceptado y mitigación comprobada en `IMP-007.2`** *(vigente para fases posteriores)* |
| **OBL-04** | Artefacto efectivo `PyMuPDF 2.2` (`PF-25`, verificado en `DEV` Win, CI Linux y contenedor `INT/E2E`), avisos D10 (`COPYING`, `GNU_AFFERO_GPL_3.0.txt`, `THIRD_PARTY_NOTICES.md` en repo e imagen backend), lockfiles/linters `IMP-004` y **aprobación humana expresa de D10** (`IMP-007.3`). Obligaciones finales de distribución/licenciamiento siguen vigentes para `GATE-07`/`IMP-033`/`IMP-035`. | **`GATE-01` → `GATE-07`/`IMP-033`/`IMP-035`** | `AGY-01` + `AGY-02` + Responsable | **Cumplido para `GATE-01`** *(obligaciones de distribución y release vigentes en `GATE-07`/`IMP-033`/`IMP-035`)* |
| **OBL-05** | Confirmar vigencia y condiciones de licencia UiPath (`UP-05` Trial), resolver `UP-08` con prueba real `HTTP Request` (`UiPath.WebAPI.Activities`), reconciliar `isAttended=false`, eliminar paquetes innecesarios (`GSuite`, `Autossential`), sustituir `file:///` por configuración portable y conservar casos válido e inválido reproducibles | **Antes y durante `IMP-023`** | Segunda integrante + `AGY-02` | Pendiente |
| **OBL-06** | Publicación definitiva de imágenes en GHCR (`PF-24`) | **`IMP-033`** | Responsable + `AGY-01` | Diferido a `IMP-033` |
| **OBL-07** | Evidencia académica externa pendiente de `IMP-001` (rúbrica, TXT ausente e identidad binaria del Word) | **`GATE-08`** | Responsable del proyecto | Excepción interna registrada |
