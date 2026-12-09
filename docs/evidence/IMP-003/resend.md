# PF-22 — Evidencia real de Resend Email API (D16)

**Fecha de verificación real:** 2026-12-09 (UTC / America/Lima) · **Entorno:** `DEV` (Antigravity CLI + entorno virtual temporal aislado)  
**Estado:** **`PASS`** en smoke test independiente de Resend Email API (aceptación API `HTTP 200` + recepción humana confirmada visualmente en Gmail).  
**Alcance y exclusión explícita:** Esta evidencia acredita únicamente el smoke independiente de `IMP-003`; **NO declara probado el workflow definitivo de n8n (`IMP-025`)**, el cual permanece pendiente.  
**Trazabilidad histórica:** **D16** autoriza **Resend Email API** como único canal operativo y elimina SMTP (y puertos 465/587) del alcance del proyecto.

## 1. Verificación previa de configuración, DNS y permisos

| Comprobación | Resultado observado |
|---|---|
| Variables `.env` | `EMAIL_PROVIDER=resend`, `EMAIL_FROM=notificaciones@docuflow-ai.omarlab.dev` (sin asignación duplicada), `EMAIL_FROM_NAME="DocuFlow AI"`, `RESEND_API_BASE_URL=https://api.resend.com`, `RESEND_API_KEY` SET, `EMAIL_TEST_RECIPIENT` SET (dominio `@gmail.com`, sin exponer dirección privada) |
| Conectividad TLS | `api.resend.com:443` → `TLSv1.3` OK (147 ms) |
| Permisos de clave (`GET /domains`) | `HTTP 401` (572 ms) · `error_name=restricted_api_key` (`This API key is restricted to only send emails`). **Confirma principio de mínimo privilegio (`sending_access` únicamente).** |
| Registros DNS de solo lectura (`docuflow-ai.omarlab.dev`) | `TXT resend._domainkey.docuflow-ai.omarlab.dev` presente (DKIM); `TXT send.docuflow-ai.omarlab.dev` presente (SPF); `MX send.docuflow-ai.omarlab.dev` presente. *(No se modificó DNS; `_dmarc` opcional no presente).* |
| Verificación efectiva del dominio | `GET /domains` no es accesible con clave `sending_access`; la verificación efectiva del dominio en Resend quedó acreditada operacionalmente al aceptar `POST /emails` con `HTTP 200` desde `notificaciones@docuflow-ai.omarlab.dev` (Resend rechaza con `HTTP 403` cualquier dominio no verificado). |
| Cuota y plan | Plan gratuito público de Resend cubre 100 correos/día (3,000/mes) sin cargos adicionales. Cabeceras de respuesta confirmaron `ratelimit-limit: 10`, `ratelimit-remaining: 9`, `ratelimit-reset: 1`. |

## 2. Resultado del único envío real autorizado

Ejecutado mediante `smoke-providers.py resend --confirm-no-additional-charge --confirm-authorized-resend-sender-recipient`:

| Campo | Evidencia observada |
|---|---|
| Timestamp UTC | `2026-12-09T18:36:41+00:00` |
| Endpoint | `POST https://api.resend.com/emails` |
| HTTP Status | **`200`** |
| Latencia | **`302 ms`** |
| Clave de idempotencia estable | `docuflow-imp003-resend-preflight-v1` |
| Identificador externo Resend (`id`) | **`01a25c17-ec5b-707a-8bf1-9ad15f8ece86`** |
| Rate-limit observado | `limit=10`, `remaining=9`, `reset=1` |
| Resultado de transporte API | **`ACCEPTED_BY_RESEND`** |
| Recepción efectiva en buzón | **`CONFIRMED_HUMAN_VISUAL`** (confirmada por el responsable en Gmail el 2026-12-09: asunto `DocuFlow AI — Resend Preflight`, remitente `DocuFlow AI <notificaciones@docuflow-ai.omarlab.dev>`, sin revelar dirección privada del destinatario) |
| Workflow definitivo n8n (`IMP-025`) | **`NOT VERIFIED`** *(fuera de alcance del smoke independiente; pendiente de implementación y prueba real en IMP-025)* |
| Archivo marcador | [attempt-resend-real.json](attempt-resend-real.json) *(conserva la salida cruda de la solicitud API y bloquea reenvíos accidentales)* |

## 3. Controles de seguridad y alcance

- **Cero reintentos automáticos:** solo se ejecutó 1 POST (1 de 1 autorizado).
- **Aislamiento de credenciales:** `RESEND_API_KEY` queda reservada exclusivamente para n8n en runtime (IMP-025) y para este smoke independiente; backend y frontend no deben recibirla.
- **Sin direcciones de simulación:** no se usaron `delivered@resend.dev` ni equivalentes; se envió al destinatario real autorizado en `.env`.

[Índice IMP-003](README.md) · [Matriz PF-01 a PF-26](matriz-preflight.md)
