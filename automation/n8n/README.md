# Automatización n8n y Resend Email API (`IMP-025` · ADR D16)

- **Estado:** Workflows exportables creados sin secretos en `automation/n8n/workflows/`.
- **Canal único autorizado (D16):** **Resend Email API** (`POST https://api.resend.com/emails`) vía nodo `HTTP Request` en n8n. Sin SMTP ni proveedores alternativos.
- **Contratos de referencia:** [notification-contract.md](../../docs/contracts/notification-contract.md), [integration-events.md](../../docs/contracts/integration-events.md), [environment-contract.md](../../docs/contracts/environment-contract.md).

## Workflows exportables (sin credenciales embebidas)

| Archivo | Ruta Webhook | Evento / Alcance |
|---|---|---|
| `workflows/docuflow-notifications-router.json` | `POST /webhook/docuflow-notifications` | Router principal compatible con `N8N_WEBHOOK_URL` de `compose.yaml` (enruta `WF-01`, `WF-02` y `WF-03`). |
| `workflows/wf-01-observacion.json` | `POST /webhook/docuflow-wf-01` | `WF-01` (`ReviewDecided OBSERVE`): envía motivo de observación y código de expediente. |
| `workflows/wf-02-rechazo.json` | `POST /webhook/docuflow-wf-02` | `WF-02` (`ReviewDecided REJECT`): envía motivo de rechazo y código de expediente. |
| `workflows/wf-03-registro-confirmado.json` | `POST /webhook/docuflow-wf-03` | `WF-03` (`RpaRegistered`): envía código externo de registro y código de expediente. |

## Credenciales privadas requeridas en n8n (fuera de Git)

Antes de activar los workflows en `http://127.0.0.1:5678`, crear en **n8n → Credentials** tres credenciales independientes tipo **Header Auth** (nunca reutilizar la misma clave):

1. **`DocuFlow Webhook Ingest Auth (N8N_WEBHOOK_TOKEN)`**
   - Header Name: `Authorization`
   - Header Value: `Bearer <valor de N8N_WEBHOOK_TOKEN en .env>`
2. **`Resend Email API Auth (RESEND_API_KEY)`**
   - Header Name: `Authorization`
   - Header Value: `Bearer <valor de RESEND_API_KEY en .env>`
3. **`DocuFlow Backend Callback Auth (N8N_API_TOKEN)`**
   - Header Name: `Authorization`
   - Header Value: `Bearer <valor de N8N_API_TOKEN en .env>`

## Reglas operativas implementadas (D16 / RN-019)

- **Acuse durable `202` / conflicto `409` / validación `422`:** valida campos obligatorios v1 y registra huella por `eventId:attemptId` antes de despachar; un replay exacto devuelve `202` sin duplicar envío; un payload distinto devuelve `409`.
- **Idempotencia Resend:** envía cabecera `Idempotency-Key: <providerIdempotencyKey>` (`docuflow/notification/{eventId}`), timeout inicial `10 s`, y `followRedirects: false` (no reenviar credenciales a otro host).
- **Clasificación estricta del resultado:**
  - HTTP `2xx` con `id` no vacío → callback `ACCEPTED` con `providerMessageId`.
  - HTTP `4xx` definitivo (distinto de `408`/`429`) → callback `FAILED` con `reasonCode`.
  - Timeout, fallo de red, `429`, `5xx` o `2xx` sin `id` verificable → callback `UNCERTAIN` con `reasonCode`.
- **Callback autenticado hacia FastAPI:** `POST http://backend:8000/api/v1/notifications/{notificationId}/result` con `X-Correlation-Id` y credencial `N8N_API_TOKEN`.
- **Destinatarios de prueba:** realizar envíos reales únicamente hacia `EMAIL_TEST_RECIPIENT` autorizado.
- **Aislamiento:** `RESEND_API_KEY` reside exclusivamente en el contenedor `n8n` en runtime; n8n mantiene volumen propio `docuflow_n8n_data` y nunca accede a SQLite.

## Importación reproducible (Docker Compose)

```powershell
# Levantar stack con n8n (perfil automation o full)
docker compose --profile automation up -d

# Importar workflows vía CLI dentro del contenedor n8n
docker compose exec n8n n8n import:workflow --separate --input=/workflows
```
