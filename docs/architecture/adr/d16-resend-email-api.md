# D16 — Resend Email API para notificaciones

| Campo | Registro |
|---|---|
| Identificador | D16 |
| Estado | Aprobado. Preflight y contratos de implementación pendientes. |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa «PH-00 · IMP-003.3 — Gemini & Resend API Preflight» que sustituye SMTP por Resend Email API como único mecanismo de envío. |

## Contexto y fuentes

La especificación Word §14.2 y RF-025 establecieron SMTP real, al igual que D07 y el catálogo D15 al cerrar internamente IMP-001. D16 es una modificación posterior aprobada que cambia el transporte y conserva los documentos de origen y los ADR históricos. Mantiene los eventos y workflows de observación, rechazo y registro confirmado, la independencia del expediente y los controles de idempotencia de D07. [Word](../../source/Info%20del%20proyecto.docx) · [D07](d07-notificaciones-outbox.md) · [D15](d15-stack-tecnologico.md)

## Decisión

- n8n envía por **Resend Email API** como único canal. El envío se efectúa mediante HTTPS/443 en `POST https://api.resend.com/emails`. El flujo queda sin SMTP ni fallback a otro proveedor.
- Conservar WF-01, WF-02 y WF-03, el outbox SQLite, el despacho idempotente por evento y la independencia administrativa. La aceptación comprobada mediante ID de Resend y la recepción efectiva conservan significados distintos. Ante incertidumbre, retener y conciliar sin reenvío automático.
- Restringir `RESEND_API_KEY` a n8n en runtime y a los smokes independientes autorizados. Preferir permiso de envío. Mantener separada la credencial del callback n8n hacia el backend y la credencial de ingreso al webhook de n8n.
- Preservar los 21 pares método/ruta de D13, incluido `POST /api/v1/notifications/{id}/result`. La adaptación del payload, persistencia e idempotencia de proveedor se formaliza como **propuesta de IMP-002**, sujeta a aprobación de contratos. No se habilita un webhook público de entrega mediante esta decisión.

## Alternativas y consecuencias

- Se evaluó conservar SMTP o añadirlo como fallback. El responsable eligió un único mecanismo HTTP.
- El cambio ofrece un identificador de aceptación del proveedor y una segunda barrera de deduplicación para el envío lógico. Introduce dependencia del permiso de envío, remitente, verificación de dominio, cuota y conectividad.
- La idempotencia del proveedor tiene ventana documentada de 24 h. La unicidad persistente y la conciliación de D07 deben seguir operando fuera de esa ventana. Esta distinción no amplía el presupuesto de pruebas externas.

## Alcance, parámetros y validación

Impacta el transporte de RF-024–026, en particular la formulación histórica de RF-025, y conserva RN-019/020 y la trazabilidad de RNF-011/013/017/018. Afecta a IMP-002/003, IMP-024–026, IMP-029/032/034 y los gates correspondientes. La equivalencia del indicador histórico de aceptación de D11 con aceptación de Resend al mismo umbral se propone para aprobación expresa.

La ejecución previa de Codex quedó bloqueada por WSAEACCES 10013 antes de las generaciones y del envío. Durante la formalización apareció evidencia posterior de IMP-003.3 que registra HTTP 200 e ID de Resend para un único envío. Es evidencia reportada de aceptación del proveedor. La recepción en buzón y la cuota exacta siguen pendientes. Antigravity CLI conserva el seguimiento de IMP-003.3. Las validaciones locales y esta formalización no constituyen pruebas de integración.

Reconsiderar mediante aprobación explícita si el único canal autorizado no puede operar con permisos, remitente, cuota o costo compatibles.

- [Evidencia de Resend](../../evidence/IMP-003/resend.md) · [Idempotencia documentada](https://resend.com/docs/dashboard/emails/idempotency-keys)
- [Contrato en revisión](../../contracts/notification-contract.md) · [Entorno en revisión](../../contracts/environment-contract.md) · [Handoff IMP-002](../../handoffs/IMP-002.md)
