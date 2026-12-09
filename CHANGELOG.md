# Changelog — DocuFlow AI

Todos los cambios relevantes del proyecto se registran aquí siguiendo una secuencia trazable por fase y unidad de implementación.

## [Unreleased]

### PH-00 — Project Definition (documentación e integración base)
- **IMP-001:** Cierre interno de baseline y formalización de ADR `D01`–`D15` (y modificación posterior `D16` para Resend Email API vía n8n).
- **IMP-002:** Ratificación y congelación contractual `v1.0.0` (`docs/contracts/manifest-v1.0.0.json`, 18 artefactos verificados por SHA-256, 31 operaciones OpenAPI, 22 tablas lógicas, 6 esquemas IA Draft 2020-12).
- **IMP-003:** Evidencias parciales de preflight `DEV` registradas (`Gemini 3.1 Flash-Lite` y `Resend Email API` verificados; `INT/E2E` y `GATE-00` permanecen abiertos).

### PH-01 — Engineering Foundation
- **IMP-004 (avance condicionado autorizado):** Fundación del monorepo, reconciliación de `.env.example` y `.env` con `environment-contract.md` (incluidos presupuestos A07), `AGENTS.md` y `README.md` operativos, `THIRD_PARTY_NOTICES.md` (D10), scripts `verify_contracts.py` y `check_secrets_guard.py`, tracker `docs/roadmap/implementation-status.md`, integración inicial en `main` y preparación de worktrees paralelos para `AGY-01` (`IMP-005`) y `AGY-02` (`IMP-006`).
