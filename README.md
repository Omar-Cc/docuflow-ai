# DocuFlow AI — Plataforma de Revisión Documental y Automatización Administrativa

Repositorio privado académico del MVP 1.0 de **DocuFlow AI** (`https://github.com/Omar-Cc/docuflow-ai`), orientado a la recepción, clasificación/extracción multimodal con IA, validación determinista, revisión humana y automatización administrativa (UiPath Attended + n8n/Resend) de trámites **DF-01 (Reembolsos)** y **DF-02 (Adquisiciones)**.

> **Estado actual:** `PH-00` conserva contratos `v1.0.0` congelados (`18/18` SHA-256) y `GATE-00` en **avance condicionado autorizado** (ítems `PH-01` resueltos; pendientes `UP-05`/`UP-08`, `PF-24` GHCR, distribución y excepciones documentales trasladados a `PH-05`/`PH-07`/`PH-08`). `PH-01` (`IMP-004`–`IMP-007`) está integrado en `main` (PR #1 `755e68c`) con **`GATE-01` cerrado formalmente (`PASS`)**. **`PH-02` (`IMP-008`–`IMP-012`) está completada e integrada en `main`** (`PR #3`–`PR #7`, último merge `72168ca`, CI `4/4 PASS` en `run 48472718589`) con **`GATE-02` cerrado formalmente (`PASS`)** ([registro GATE-02](docs/evidence/GATE-02/README.md)). **`PH-03` preparada** con **`IMP-013` (`AGY-01`) lista** en `feat/imp-013-ai-workflow` (aún sin iniciar implementación; `GATE-03` pendiente). Ver [estado de implementación](docs/roadmap/implementation-status.md).

---

## Arquitectura y stack autorizado (D01–D16)

- **Arquitectura:** Monolito modular con backend autoritativo, persistencia SQLite con volúmenes independientes, custodia inmutable de originales y revisiones, Transactional Outbox y contratos versionados (`v1.0.0`).
- **Backend (`AGY-01`):** Python 3.12+, FastAPI, Uvicorn, Pydantic/Settings, SQLAlchemy, Alembic, SQLite, HTTPX, PyJWT, `argon2-cffi`, `google-genai` (`gemini-3.1-flash-lite`, thinking `MINIMAL`), Pillow, PyMuPDF (GNU AGPL v3 bajo D10), `prometheus-client`, Pytest, Ruff.
- **Frontend (`AGY-02`):** React, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Router, TanStack Query, React Hook Form, Zod, React-PDF, Recharts, Vitest, Testing Library, ESLint, Prettier.
- **Automatización y observabilidad:** UiPath Attended sobre portal legacy simulado independiente, n8n (`WF-01`–`WF-03`) enviando exclusivamente vía **Resend Email API** (`D16`, sin SMTP), Prometheus, Grafana, Docker Compose, GitHub Actions y GHCR (diferido a `IMP-007`/`IMP-033`).

---

## Estructura del monorepo

```text
docuflow-ai/
  AGENTS.md                        # Protocolo operativo para AGY-01 y AGY-02
  README.md                        # Guía principal del repositorio
  THIRD_PARTY_NOTICES.md           # Obligaciones D10 (PyMuPDF GNU AGPL v3) y avisos
  CHANGELOG.md                     # Historial de cambios por unidad
  .env.example                     # Plantilla de entorno v1.0.0 (sin secretos)
  .gitignore / .dockerignore / .gitattributes / .editorconfig
  .github/                         # Plantilla PR y guía de workflows CI (IMP-007)
  backend/                         # Monolito FastAPI/SQLite/Alembic (AGY-01, IMP-005+)
  frontend/                        # Aplicación React/Vite/TS (AGY-02, IMP-006+)
  legacy-portal/                   # Portal legacy simulado independiente (IMP-021)
  automation/
    uipath/                        # Proyecto UiPath Attended (IMP-023)
    n8n/                           # Workflows WF-01..WF-03 + Resend (IMP-025)
  deploy/                          # Docker Compose y perfiles locales (IMP-007/033)
  monitoring/
    prometheus/                    # Scraping /metrics (IMP-029)
    grafana/                       # Dashboards aprovisionados (IMP-030)
  scripts/
    verify_roadmap.py              # Integridad byte a byte del roadmap y Word original
    verify_contracts.py            # Verificación 18/18 SHA-256 de manifest-v1.0.0.json
    check_secrets_guard.py         # Comprobación local de protección de secretos
  tests/
    e2e/                           # Suite Playwright y matriz TC-01..TC-24 (IMP-032)
  docs/
    source/                        # Especificación Word original
    architecture/adr/              # ADR canónicos D01–D16
    contracts/                     # OpenAPI 1.0.0, esquemas IA, eventos, RPA, n8n, entorno y manifest-v1.0.0.json
    domain/                        # Modelo lógico (22 tablas), estados (11), reglas (35 RN) y RBAC
    quality/                       # Estándares de código, Git y paralelismo
    roadmap/                       # Roadmap preservado, 58 fragmentos y tracker implementation-status.md
    handoffs/                      # Handoffs IMP-001, IMP-002, IMP-004...
    evidence/                      # Evidencias sanitizadas IMP-002 e IMP-003
```

---

## Comandos de verificación disponibles (`IMP-004`–`IMP-007`)

Ejecutar desde la raíz del repositorio o worktree:

```powershell
# Integridad del roadmap preservado (58 fragmentos, 35 fichas, Word original)
python scripts/verify_roadmap.py

# Integridad de los 18 artefactos contractuales congelados v1.0.0
python scripts/verify_contracts.py

# Protección de secretos y exclusión de .env (archivos rastreados o en staging)
python scripts/check_secrets_guard.py --tracked
python scripts/check_secrets_guard.py --staged

# Validación segura de Docker Compose sin imprimir secretos de .env
docker compose --env-file .env.example config
```

Verificación de aplicaciones (`backend/` y `frontend/`):

```powershell
# Backend (desde backend/)
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -v

# Frontend (desde frontend/)
pnpm install --frozen-lockfile
pnpm format:check
pnpm typecheck
pnpm lint
pnpm test
pnpm build
```

Consultar [deploy/README.md](deploy/README.md) y la [guía ejecutable INT/E2E](deploy/int-e2e-guide.md) para construir y levantar el stack con Docker Compose.

---

## Configuración de entorno y seguridad

1. Revisar [docs/contracts/environment-contract.md](docs/contracts/environment-contract.md) y [.env.example](.env.example).
2. Configurar `.env` únicamente en el entorno local autorizado (`.env` está excluido de Git y Docker build context).
3. Respetar la separación estricta de secretos por componente:
   - `RESEND_API_KEY`: exclusivo de **n8n** en runtime (nunca en backend ni frontend).
   - `UIPATH_API_TOKEN`, `N8N_WEBHOOK_TOKEN` y `N8N_API_TOKEN`: credenciales técnicas distintas y separadas.
   - Frontend: solo parámetros públicos (`API_PUBLIC_BASE_URL`); nunca secretos ni prefijos `VITE_*` sensibles.
4. No copiar `.env` automáticamente entre worktrees.

---

## Desarrollo paralelo mediante Git Worktrees

- **Directorio de integración (`main`):** `docuflow-ai` (reservado a integración controlada).
- **AGY-01 — Backend (`IMP-013` lista; aún sin iniciar):** rama `feat/imp-013-ai-workflow` en directorio hermano `../docuflow-ai-backend`.
- **AGY-02 — Frontend (sobre `main` integrado; `IMP-018` aún no iniciada):** directorio hermano `../docuflow-ai-frontend` (conservando `feat/imp-012-document-intake` y ramas históricas).

Consultar [AGENTS.md](AGENTS.md), [docs/quality/coding-standards.md](docs/quality/coding-standards.md) y [docs/handoffs/IMP-004.md](docs/handoffs/IMP-004.md) antes de iniciar trabajo en cualquiera de las ramas.

---

## Documentación clave y licencias

- [Índice operativo del roadmap](docs/roadmap/INDEX.md) y [Tracker de implementación](docs/roadmap/implementation-status.md)
- [ADR canónicos D01–D16](docs/architecture/adr/README.md)
- [Manifiesto contractual congelado v1.0.0](docs/contracts/manifest-v1.0.0.json)
- [Handoff IMP-001](docs/handoffs/IMP-001.md) · [Handoff IMP-002](docs/handoffs/IMP-002.md) · [Handoff IMP-004](docs/handoffs/IMP-004.md)
- [Avisos de terceros y obligaciones PyMuPDF (D10)](THIRD_PARTY_NOTICES.md)
