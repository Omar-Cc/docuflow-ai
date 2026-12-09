# Automatización n8n y Resend Email API (`IMP-025`)

- **Estado:** Punto de entrada preparado en `IMP-004` (sin workflows exportados aún).
- **Alcance:** Workflows privados `WF-01` (Observado), `WF-02` (Rechazado) y `WF-03` (Registrado), operando exclusivamente con **Resend Email API** (`POST https://api.resend.com/emails`) conforme a [D16](../../docs/architecture/adr/d16-resend-email-api.md).
- **Contratos de referencia:** [notification-contract.md](../../docs/contracts/notification-contract.md), [integration-events.md](../../docs/contracts/integration-events.md), [environment-contract.md](../../docs/contracts/environment-contract.md).
- **Reglas de seguridad:**
  - `RESEND_API_KEY` reside **exclusivamente en el runtime de n8n** (nunca en backend ni frontend).
  - Credenciales separadas: `N8N_WEBHOOK_TOKEN` (ingreso backend → n8n) y `N8N_API_TOKEN` (callback n8n → `POST /api/v1/notifications/{id}/result`).
  - n8n mantiene su propio volumen persistente y nunca accede a SQLite de DocuFlow.
