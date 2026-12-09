# GitHub Actions Workflows (`IMP-007` / `IMP-033`)

- **Estado:** Directorio preparado en `IMP-004`. Los workflows YAML de CI (`lint`, `typecheck`, `tests`, `build`, verificación de roadmap y contratos) se crean en `IMP-007` una vez inicializados los manifiestos y lockfiles de `backend/` (`IMP-005`) y `frontend/` (`IMP-006`).
- **Política:**
  - Los PR no requieren secretos de proveedores externos (`GEMINI_API_KEY`, `RESEND_API_KEY`).
  - La publicación de imágenes en GHCR se difiere a `IMP-007`/`IMP-033` mediante `GITHUB_TOKEN` con `packages: write`, condicionada al cumplimiento de D10 (`THIRD_PARTY_NOTICES.md`).
  - Dependabot y escaneo Trivy se configuran junto con los lockfiles reales en `IMP-007`/`IMP-031`.
