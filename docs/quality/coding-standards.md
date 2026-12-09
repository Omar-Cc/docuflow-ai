# Estándares de Código, Git y Desarrollo Paralelo — DocuFlow AI

**Versión base:** `IMP-004` · **Contrato vigente:** `v1.0.0` ([manifest-v1.0.0.json](../contracts/manifest-v1.0.0.json))

## 1. Propiedad de archivos y límites paralelos

| Componente / Ruta | Propietario principal | Coordinación requerida |
|---|---|---|
| `backend/**` | **AGY-01 — Backend & Architecture** | No modificar desde AGY-02. |
| `frontend/**` | **AGY-02 — Frontend & Integration** | No modificar desde AGY-01. |
| `automation/uipath/**`, `tests/e2e/**`, `docs/evidence/IMP-003/**` | **AGY-02 — Frontend & Integration** | Solo lectura para AGY-01 salvo solicitud expresa. |
| `automation/n8n/**`, `legacy-portal/**`, `deploy/**`, `monitoring/**`, `.github/**` | **AGY-01** (diseño/base) + **AGY-02** (validación `INT/E2E`) | Cambios coordinados por unidad asignada, sin edición simultánea. |
| `docs/contracts/**`, `docs/domain/**`, `docs/architecture/adr/**`, `AGENTS.md`, `docs/roadmap/implementation-status.md`, `.env.example` | **Integración controlada en `main`** | Nunca modificar simultáneamente desde ramas paralelas; cualquier cambio contractual requiere aprobación humana, ADR y nueva versión del manifiesto. |

## 2. Convenciones de código

- **Backend (Python 3.12+):** tipado explícito, `Ruff` (`line-length = 100`, reglas `E,F,I,UP,B,S`), `Pytest`, `Decimal` con precisión ≥50 y `ROUND_HALF_UP` para cálculos monetarios (nunca `float`), `PRAGMA foreign_keys=ON` y transacciones SQLite breves sin llamadas de red dentro de la transacción.
- **Frontend (TypeScript estricto):** React + Vite + Tailwind + shadcn/ui + TanStack Router + TanStack Query + React Hook Form + Zod, formato con `Prettier` (`frontend/.prettierrc.json`) y lint con `ESLint`, pruebas con `Vitest` y `Testing Library`. Sin secretos ni tokens técnicos en cliente.
- **Finales de línea y codificación:** UTF-8 sin BOM, `LF` (`end_of_line = lf` en `.editorconfig` y `.gitattributes` para todos los contratos, dominio, roadmap y scripts).

## 3. Convenciones Git

- **Rama principal:** `main` (directorio raíz `docuflow-ai` reservado para integración controlada).
- **Ramas por unidad:** `feat/imp-xxx-descripcion`, `fix/imp-xxx-descripcion`, `docs/imp-xxx-descripcion`.
- **Commits:** Conventional Commits con ID de unidad, ej. `feat(imp-005): configurar FastAPI, SQLAlchemy y migracion inicial`.
- **Staging:** siempre selectivo por archivo o directorio verificado; prohibido `git add .` a ciegas. Prohibido `--force` en ramas compartidas.
- **Worktrees:** trabajo paralelo obligatorio en worktrees hermanos separados, nunca compartiendo directorio de trabajo ni copiando `.env` automáticamente.

## 4. Higiene de secretos y datos

- Nunca versionar `.env`, claves API, tokens, contraseñas, certificados, bases SQLite locales ni documentos reales con PII.
- Ejecutar `python scripts/check_secrets_guard.py --staged` antes de cada commit.
- Mantener `RESEND_API_KEY` aislada exclusivamente en el runtime de n8n.
