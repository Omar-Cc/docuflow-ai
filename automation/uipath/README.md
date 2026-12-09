# Automatización UiPath Attended (`IMP-023`)

- **Estado:** Punto de entrada preparado en `IMP-004` (sin proyecto Studio ni workflows aún).
- **Entorno de ejecución:** Windows con sesión interactiva en `INT/E2E` (`AGY-02 — Frontend & Integration`).
- **Contratos de referencia:** [rpa-contract.md](../../docs/contracts/rpa-contract.md), [openapi.yaml](../../docs/contracts/openapi.yaml).
- **Reglas de seguridad:** Autenticación exclusiva con `UIPATH_API_TOKEN` hacia `/api/v1/rpa/jobs/claim` y `/api/v1/rpa/jobs/{id}/result`; sin acceso a SQLite de DocuFlow ni a credenciales humanas o de n8n; modo `RECONCILE` obligatorio ante incertidumbre.
