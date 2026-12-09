# AGENTS.md — Instrucciones Operativas de DocuFlow AI

Este documento define las reglas operativas vigentes del repositorio privado `Omar-Cc/docuflow-ai` a partir de `IMP-004` (PH-01). Sustituye al borrador de bootstrap inicial y rige para todos los agentes e integradores humanos.

---

## 1. Identidades operativas y responsabilidades

Codex CLI dejó definitivamente de participar en el proyecto. El desarrollo se coordina entre dos instancias independientes de Antigravity sobre el mismo repositorio mediante Git Worktrees separados:

| Identidad | Rol y alcance principal | Unidades típicas |
|---|---|---|
| **AGY-01 — Backend & Architecture** | Arquitectura, contratos, backend FastAPI/SQLite/Alembic, motor de reglas, extracción Gemini, outbox, infraestructura base y CI/Compose base. | `IMP-004`, `IMP-005`, `IMP-007` (base), `IMP-008`, `IMP-010`, `IMP-011`, `IMP-013`–`IMP-017`, `IMP-019`, `IMP-021`, `IMP-022`, `IMP-024`, `IMP-027`, `IMP-029`, `IMP-031`, `IMP-033` |
| **AGY-02 — Frontend & Integration** | Frontend React/Vite/TS/Design System, integración UI, evidencias de entorno `INT/E2E`, automatización atendida UiPath, validación n8n/E2E y observabilidad UI. | `IMP-003` (`INT/E2E`), `IMP-006`, `IMP-009`, `IMP-012`, `IMP-018`, `IMP-020`, `IMP-023`, `IMP-025` (`INT/E2E`), `IMP-026`, `IMP-028`, `IMP-030`, `IMP-032` |

### Límites de modificación por componente

- **AGY-01** edita `backend/**` y la base de infraestructura/backend de su unidad asignada. **No edita `frontend/**` ni `docs/evidence/IMP-003/**`.**
- **AGY-02** edita `frontend/**`, `automation/uipath/**`, `tests/e2e/**` y `docs/evidence/IMP-003/**` según su unidad asignada. **No edita `backend/**`.**
- **Archivos compartidos (sin edición simultánea):** `docs/contracts/**`, `docs/domain/**`, `docs/architecture/adr/**`, `AGENTS.md`, `README.md`, `.env.example`, `deploy/**`, `.github/**` y `docs/roadmap/implementation-status.md`. Toda modificación se coordina en integración controlada sobre `main` (directorio raíz `docuflow-ai`).

---

## 2. Fuente normativa y orden de precedencia

1. **Especificación normativa original:** `docs/source/Info del proyecto.docx` (incluidas sus 4 figuras).
2. **ADR aprobados:** `docs/architecture/adr/d01-*.md` a `d16-*.md` ([índice canónico](docs/architecture/adr/README.md)).
3. **Contratos congelados `v1.0.0`:** [docs/contracts/manifest-v1.0.0.json](docs/contracts/manifest-v1.0.0.json) y sus 18 artefactos (31 operaciones OpenAPI, 22 tablas lógicas, 11 estados públicos, 35 reglas RN, 6 esquemas IA Draft 2020-12, contratos RPA, n8n/Resend y entorno).
4. **Planificación preservada:** `docs/roadmap/master-development-roadmap.md` y sus 58 fragmentos literales (no editar ni regenerar).

Si surge una contradicción, requisito faltante o necesidad de cambio de alcance/contrato, **no resolverla silenciosamente**: documentar fuente exacta, impacto y alternativas, y esperar decisión humana expresa.

---

## 3. Consumo obligatorio del contrato `v1.0.0` y verificación de hashes

Ambos agentes (**AGY-01** y **AGY-02**) deben consumir exactamente la misma versión contractual **`1.0.0`** fijada en `docs/contracts/manifest-v1.0.0.json`.

### Comandos obligatorios de entrada y cierre (desde la raíz del worktree)

```powershell
# 1. Verificar integridad del roadmap preservado y Word original
python scripts/verify_roadmap.py

# 2. Verificar 18/18 hashes SHA-256 de los contratos congelados v1.0.0
python scripts/verify_contracts.py

# 3. Verificar proteccion de secretos y ausencia de archivos prohibidos
python scripts/check_secrets_guard.py --tracked
```

### Política de cambios contractuales

- Los **18 artefactos congelados** listados en `docs/contracts/manifest-v1.0.0.json` son **inmutables** durante la implementación de `v1.0.0`.
- Ningún agente puede inventar endpoints, estados, roles, tablas, campos ni errores fuera de `openapi.yaml` y `docs/domain/`.
- Cualquier cambio incompatible requiere: (1) aprobación humana expresa, (2) ADR o actualización documentada, (3) revisión conjunta AGY-01 / AGY-02, (4) nueva versión contractual (`1.1.0` / `2.0.0`) y (5) nuevo manifiesto verificado con SHA-256.

---

## 4. Convenciones de código y Git

Detalle completo en [docs/quality/coding-standards.md](docs/quality/coding-standards.md):

- **Stack obligatorio (D15 / D16):**
  - Backend: Python 3.12+, FastAPI, Uvicorn, Pydantic/Settings, SQLAlchemy, Alembic, SQLite (`PRAGMA foreign_keys=ON`, diario tradicional inicial), HTTPX, PyJWT, `argon2-cffi`, `google-genai`, Pillow, PyMuPDF (D10), `prometheus-client`, Pytest, Ruff.
  - Frontend: React, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Router, TanStack Query, React Hook Form, Zod, React-PDF, Recharts, Vitest, Testing Library, ESLint, Prettier.
  - Automatización y observabilidad: UiPath Attended, n8n + Resend Email API (`D16`, sin SMTP), Prometheus, Grafana, Docker Compose, GitHub Actions, GHCR.
  - No añadir bases de datos, brokers (Redis/Celery/RabbitMQ), WebSockets, proveedores IA/email alternativos ni servicios fuera de D15/D16 sin autorización.
- **Ramas y worktrees:**
  - `main` en `docuflow-ai` queda reservado para integración controlada.
  - Cada unidad trabaja en su rama corta (`feat/imp-xxx-descripcion`, `fix/imp-xxx-descripcion`) dentro de un worktree hermano independiente.
- **Commits y PR:**
  - Formato: `<tipo>(imp-xxx): <resumen>` (`feat`, `fix`, `test`, `docs`, `chore`).
  - **Staging selectivo obligatorio** por archivo o ruta revisada. **Prohibido `git add .`** y **prohibido `--force` en ramas compartidas**.
  - Usar `.github/PULL_REQUEST_TEMPLATE.md` en cada PR.

---

## 5. Pruebas obligatorias y honestidad de evidencia

- **Protocolo de entrada:** leer `AGENTS.md`, `docs/roadmap/implementation-status.md`, la ficha `docs/roadmap/units/PH-xx/IMP-xxx.md`, los ADR aplicables, contratos `v1.0.0` y handoffs previos; ejecutar `verify_roadmap.py` y `verify_contracts.py`; verificar rama y `git status`.
- **Diferenciación estricta:** toda prueba reportada debe etiquetarse como `estático`, `mock`, `real` o `no ejecutada`. **Nunca** marcar integración real, build, lockfile o gate como verificado con mocks ni sobre componentes aún no inicializados.
- **Proveedores externos:** no repetir llamadas a Google Gemini ni envíos a Resend fuera de las unidades expresamente autorizadas (`IMP-014`, `IMP-025`, `IMP-032`, `IMP-034`).
- **Datos sintéticos:** prohibido usar datos personales reales (PII) en fixtures, tests, capturas o logs.

---

## 6. Política de secretos y licencias (D10 / D16)

- `.env` **nunca** entra en Git ni en el contexto de build Docker. No copiar `.env` automáticamente entre worktrees.
- Nunca imprimir, pegar ni registrar valores de `GEMINI_API_KEY`, `RESEND_API_KEY`, `JWT_SECRET_KEY`, `UIPATH_API_TOKEN`, `N8N_API_TOKEN`, `N8N_WEBHOOK_TOKEN`, `N8N_ENCRYPTION_KEY`, `GF_SECURITY_ADMIN_PASSWORD` ni `GHCR_TOKEN`.
- `RESEND_API_KEY` se inyecta **exclusivamente en n8n durante runtime** (nunca en backend ni frontend).
- El frontend recibe únicamente parámetros públicos (`API_PUBLIC_BASE_URL` y configuración no sensible); jamás secretos con prefijos `VITE_*`.
- Antes de distribuir código o imágenes Docker que incorporen `PyMuPDF`, verificar versión exacta, wheel, `COPYING` y actualizar [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) conforme a D10 (`GATE-01`).

---

## 7. Handoffs, registro de avance y excepción vigente

- Al concluir cada unidad o etapa, crear/actualizar `docs/handoffs/IMP-xxx.md` y actualizar [docs/roadmap/implementation-status.md](docs/roadmap/implementation-status.md) conforme a `§14` (ID, SHA/PR, alcance realizado y excluido, archivos, comandos exactos, resultados por tipo de prueba, limitaciones, bloqueos y siguiente unidad).
- **Excepción operativa controlada vigente (2026-12-09):** el responsable autorizó iniciar `IMP-004` y habilitar el desarrollo aislado posterior de `IMP-005` e `IMP-006` sin esperar el cierre completo de `INT/E2E` (`IMP-003`). **IMP-003 y GATE-00 permanecen abiertos** hasta completar sus criterios pendientes y recibir aprobación humana formal.
