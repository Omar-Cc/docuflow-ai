# GitHub Actions Workflows (`IMP-007` / `IMP-033`)

- **Estado (`IMP-007`):** Pipeline real de CI implementado en [ci.yml](ci.yml) para `pull_request` hacia `main`, `push` en `main` y `workflow_dispatch`.
- **Jobs activos en `ci.yml`:**
  1. **`integrity-and-secrets`:** `verify_roadmap.py`, `verify_contracts.py` (`18/18` SHA-256), `check_secrets_guard.py --tracked` y verificación de avisos D10 (`THIRD_PARTY_NOTICES.md`, `backend/licenses/`).
  2. **`backend`:** `uv sync --locked`, `ruff check`, `ruff format --check`, `pytest -v`, ciclo completo Alembic (`upgrade head` → `check` → `downgrade base` → `upgrade head`) e inspección del wheel Linux efectivo de `pymupdf==2.2` (D10).
  3. **`frontend`:** `pnpm install --frozen-lockfile`, `pnpm format:check`, `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build` y verificación del worker local `pdf.worker.min-*.mjs` sin secretos en `dist/`.
  4. **`docker-compose-smoke`:** validación de `compose.yaml` con `.env.example`, build y arranque de `backend` + `frontend` en Linux, usuarios no root, aislamiento de entorno (`RESEND_API_KEY` ausente), avisos D10 dentro de la imagen, smoke HTTP/CORS/SPA/PDF worker y persistencia SQLite tras `docker compose restart backend`.
- **Política de seguridad y alcance:**
  - Permisos mínimos en el workflow: `permissions: contents: read`.
  - Sin secretos reales ni llamadas a Gemini, Resend o UiPath en GitHub Actions.
  - **Sin publicación en GHCR durante `IMP-007`:** la publicación definitiva de imágenes mediante `GITHUB_TOKEN` efímero con `packages: write` (y revisión final D10) corresponde a `IMP-033`.
  - Dependabot y escaneo Trivy se incorporan en `IMP-031`/`IMP-033`.
