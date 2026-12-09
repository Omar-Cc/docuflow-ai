# Notificaciones mediante n8n y Resend Email API

**Contrato 1.0.0 · Ratificado en IMP-002.3.** D16 y A05/A07–A09 fijan transporte, persistencia, idempotencia, callback y medición. [Word §14.2 y figura 6](../source/Info%20del%20proyecto.docx) · [D05](../architecture/adr/d05-idempotencia-rpa.md) · [D07](../architecture/adr/d07-notificaciones-outbox.md) · [D16](../architecture/adr/d16-resend-email-api.md) · [Eventos internos](integration-events.md) · [OpenAPI](openapi.yaml)

| Workflow | Evento | Datos requeridos |
|---|---|---|
| WF-01 | ReviewDecided OBSERVE | Motivo visible de observación y código de expediente. |
| WF-02 | ReviewDecided REJECT | Motivo visible de rechazo y código de expediente. |
| WF-03 | RpaRegistered | Código externo y código de expediente. |

## Despacho y callback

Backend → webhook privado de n8n. Credencial de ingreso dedicada distinta de la de callback. Cuerpo v1 incluye eventId, notificationId, attemptId, correlationId, workflow, recipient, expedientCode, providerIdempotencyKey, schemaVersion=1 y, según workflow, reason o externalCode. El webhook privado devuelve 202 tras guardar recepción durable, 409 si el mismo eventId/attemptId tiene un payload distinto. El acuse solo acredita recepción por n8n. Si el callback ya resolvió el intento al procesar el acuse, conservar su resolución y cerrar el lease sin retroceder el estado. CAS compara siempre evento e intento. El workflow determina la plantilla. Los motivos y datos se tratan como contenido. El destinatario se deriva de la cuenta autorizada y queda fijado para la notificación. En pruebas usar únicamente destinatario autorizado y datos sintéticos.

```json
{
  "eventId": "00000000-0000-4000-8000-000000000081",
  "notificationId": "00000000-0000-4000-8000-000000000041",
  "attemptId": "00000000-0000-4000-8000-000000000042",
  "correlationId": "00000000-0000-4000-8000-000000000099",
  "schemaVersion": 1,
  "workflow": "WF-03",
  "providerIdempotencyKey": "docuflow/notification/00000000-0000-4000-8000-000000000081",
  "recipient": "solicitante@example.test",
  "expedientCode": "EXP-SINT-0001",
  "externalCode": "LEG-SINT-0001"
}
```

n8n → **POST https://api.resend.com/emails** por HTTPS/443 con su credencial de envío, cabecera `Idempotency-Key` y cuerpo de correo con remitente autorizado, destinatario único, asunto y contenido. Una respuesta exitosa con ID no vacío da evidencia de aceptación por Resend. Una respuesta ambigua o exitosa sin ID verificable exige conciliación. [API de envío](https://resend.com/docs/api-reference/emails/send-email)

n8n → **POST /api/v1/notifications/{id}/result** con credencial exclusiva de callback backend, eventId, attemptId, occurredAt y status ACCEPTED, FAILED o UNCERTAIN. El esquema exige `providerMessageId` en ACCEPTED y `reasonCode` en FAILED/UNCERTAIN. FAILED requiere evidencia de no aceptación. UNCERTAIN cubre respuesta perdida, desconexión ambigua o ausencia de evidencia fiable. Devolver 200 si el resultado se aplica o se reproduce exactamente y 409 ante intento obsoleto o resultado incompatible. Validar estado, evento e intento y derivar la correlación del evento persistido. El ID externo de Resend es opaco y distinto de los IDs internos.

```json
{
  "eventId": "00000000-0000-4000-8000-000000000081",
  "attemptId": "00000000-0000-4000-8000-000000000042",
  "occurredAt": "2026-12-09T17:00:00Z",
  "status": "ACCEPTED",
  "providerMessageId": "00000000-0000-4000-8000-000000000083"
}
```

## Idempotencia, incertidumbre y auditoría

- **Unicidad persistente.** Una notificación por eventId. n8n registra evento, intento, clave de proveedor y huella del cuerpo antes de enviar. Un replay de despacho devuelve el resultado persistido si existe. Un intento nuevo solo es elegible con evidencia de no envío o de no aceptación. Se deben probar persistencia y exclusión concurrente en n8n.
- **Idempotencia de Resend.** El contrato usa una clave estable por envío lógico, `docuflow/notification/{eventId}`, persistida desde el outbox y compartida por sus intentos autorizados. Mantener el mismo cuerpo final congelado para esa clave. Un cambio de cuerpo con la misma clave se trata como conflicto, sin generar automáticamente una nueva clave. La ventana del proveedor de 24 h es independiente del replay REST interno y no sustituye la unicidad por evento. [Ventana y conflictos de idempotencia](https://resend.com/docs/dashboard/emails/idempotency-keys)
- **Resultado incierto.** Guardar UNCERTAIN, retener despacho y conciliar con historial n8n y evidencia de Resend por correlación. Un callback auténtico tardío puede resolver la incertidumbre si corresponde al intento pendiente, sin efecto anterior incompatible y sin haber sido reemplazado. Una aceptación confirmada es terminal. La expiración de la ventana no autoriza un reenvío automático. El contrato mantiene la ruta de callback existente. Esta versión excluye webhooks públicos y proveedores alternativos.
- **Aceptación y entrega.** ACCEPTED indica aceptación por Resend. La recepción efectiva requiere evidencia separada. Auditoría conserva correlación, fecha, workflow, intento, resultado, ID externo cuando corresponda y actor. Excluir claves y encabezados de autenticación. Los resultados de correo conservan independiente el estado del expediente.

A07 fija 10 s de timeout HTTP hacia n8n y un lease de salida de 30 s para tomar y registrar el despacho. Contar hasta tres despachos, con esperas de 10 y 60 s solo tras fallo conocido sin efecto. Registrar y liberar el lease de salida al recibir el acuse durable. La espera de resultado de 120 s se mide desde el inicio del despacho del intento, con el acuse de n8n y el trabajo del workflow dentro de esa ventana. El timeout inicial n8n → Resend es 10 s. Limitarlo también al presupuesto restante, reservando margen para el callback. Vencer la espera sin resultado conserva UNCERTAIN. El lease corto no autoriza un nuevo despacho de una notificación que ya espera resultado. Toda llamada externa ocurre fuera de la transacción SQLite. IMP-025 verificará el workflow integrado. [Entorno](environment-contract.md) · [Estados](../domain/state-machine.md) · [Evidencia previa](../evidence/IMP-003/resend.md)

## Indicadores de D11 y A09

- **Aceptación ≥95 %.** Dividir notificaciones lógicas únicas con aceptación acreditada y providerMessageId por notificaciones lógicas únicas reales con al menos un intento iniciado contra Resend. Incluir las inciertas en el denominador. Excluir simulaciones. Registrar aparte bloqueos previos al intento. Con denominador cero, marcar no evaluado.
- **Cobertura de despacho.** Dividir notificaciones lógicas obligatorias reales únicas con al menos un intento iniciado contra Resend por todas las notificaciones lógicas obligatorias reales únicas generadas. El denominador incluye pendientes, bloqueadas y no intentadas. Con denominador cero, marcar no evaluado.
- Usar eventId para deduplicar. No contar reintentos como nuevas notificaciones. El inicio de un intento contra Resend requiere evidencia del historial durable de n8n o del proveedor. Crear el outbox, enviar a n8n o recibir su acuse no acredita este inicio. Registrar la recepción efectiva por separado. El smoke autorizado es evidencia independiente del canal, ajena al conjunto de medición.
