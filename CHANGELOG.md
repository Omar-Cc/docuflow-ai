# Changelog — DocuFlow AI

Todos los cambios relevantes del proyecto se registran aquí siguiendo una secuencia trazable por fase y unidad de implementación.

## [Unreleased]

### PH-00 — Project Definition (documentación e integración base)
- **IMP-001:** Cierre interno de baseline y formalización de ADR `D01`–`D15` (y modificación posterior `D16` para Resend Email API vía n8n).
- **IMP-002:** Ratificación y congelación contractual `v1.0.0` (`docs/contracts/manifest-v1.0.0.json`, 18 artefactos verificados por SHA-256, 31 operaciones OpenAPI, 22 tablas lógicas, 6 esquemas IA Draft 2020-12).
- **IMP-003:** Evidencias parciales de preflight `DEV` registradas (`Gemini 3.1 Flash-Lite` y `Resend Email API` verificados; `INT/E2E` y `GATE-00` permanecen abiertos).

### PH-01 — Engineering Foundation (`GATE-01` cerrado formalmente)
- **IMP-004 (verificado):** Fundación del monorepo, reconciliación de `.env.example` y `.env` con `environment-contract.md` (incluidos presupuestos A07), `AGENTS.md` y `README.md` operativos, `THIRD_PARTY_NOTICES.md` (D10), scripts `verify_contracts.py` y `check_secrets_guard.py`, tracker `docs/roadmap/implementation-status.md`, clon limpio `DEV`/`INT-E2E`, lockfiles y linters verificados en `main`.
- **IMP-005 (verificado en `main`, PR #1 `755e68c`):** Fundamentos backend FastAPI/Uvicorn, Python 3.13, SQLAlchemy/SQLite (D08), migración inicial Alembic `0001_initial_schema` con 22 tablas congeladas, `GET /health`, auditoría transaccional RN-020, aritmética monetaria PEN `MONETARY_OVERFLOW`, `uv.lock`, `42` pruebas Pytest y textos de licencia `PyMuPDF 2.2` (D10).
- **IMP-006 (verificado en `main`, PR #1 `755e68c`):** Fundamentos frontend React 19/Vite 8/TypeScript estricto, Tailwind v4 + shadcn/ui, Design System *Archival Precision*, TanStack Router/Query, React Hook Form + Zod v4, React-PDF con worker local, cliente REST tipado OpenAPI `v1.0.0`, `pnpm-lock.yaml`, `19` pruebas Vitest y `6` evidencias visuales.
- **IMP-007 (verificado en `main`, PR #1 `755e68c` — `GATE-01` cerrado):** Integración controlada de `IMP-005` e `IMP-006`, Dockerfiles multietapa reproducibles no root (`deploy/docker/`), `compose.yaml` loopback-only con volúmenes aislados, pipeline real de GitHub Actions (`.github/workflows/ci.yml`, `4/4 PASS` en `run 48442587158`), validación real `INT/E2E` (`15/15 PASS`, `docs/evidence/IMP-007/`), aprobación humana expresa de D10 y cierre formal de `GATE-01`.
