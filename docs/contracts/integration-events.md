# Eventos internos y publicación durable

**Contrato 1.0.0 · Ratificado en IMP-002.3.** [Word §§7, 11, 14–15](../source/Info%20del%20proyecto.docx) · [D02, D05, D07, D08](../architecture/adr/README.md) · [Modelo](../domain/data-model.md) · [Estados](../domain/state-machine.md)

## Sobre v1

| Campo | Tipo | Invariante |
|---|---|---|
| eventId | UUID | Único e inmutable. ID reutilizado al reproducir el mismo evento. |
| type | string enum | Nombre estable, distingue transición y hecho. |
| schemaVersion | entero | 1 para los eventos de este contrato. Versión desconocida se registra para revisión y no se procesa. |
| occurredAt | timestamp UTC | Fecha de la transición confirmada, antes de despacho. |
| expedientId | UUID | ID interno del expediente. |
| revisionId | UUID o null | Null solo si la acción es anterior a una presentación o no trabaja sobre una revisión. |
| aggregateVersion | entero positivo | Orden por expediente. APROBADO y PENDIENTE_REGISTRO usan versiones consecutivas. |
| correlationId | UUID | Propaga la causa de negocio relevante, incluso en reintentos. |
| payload | objeto según type | Datos mínimos. Nunca credenciales, URL de almacenamiento ni originales. |

Ejemplo sintético de hecho posterior a la decisión.

```json
{
  "eventId": "00000000-0000-4000-8000-000000000081",
  "type": "RpaRegistered",
  "schemaVersion": 1,
  "occurredAt": "2026-12-09T17:00:00Z",
  "expedientId": "00000000-0000-4000-8000-000000000001",
  "revisionId": "00000000-0000-4000-8000-000000000002",
  "aggregateVersion": 9,
  "correlationId": "00000000-0000-4000-8000-000000000099",
  "payload": {
    "jobId": "00000000-0000-4000-8000-000000000021",
    "attemptId": "00000000-0000-4000-8000-000000000022",
    "externalCode": "LEG-SINT-0001"
  }
}
```

## Tipos, cargas y consumidores

| Tipo | Productor | Carga v1 además del sobre | Consumidores y efecto |
|---|---|---|---|
| ExpedientCreated | Expedientes | procedureCode, state=BORRADOR | Historial, métricas. |
| ExpedientSubmitted | Presentación | sourceState, state=PRESENTADO, revisionNo, processingJobId | Historial, métricas. El trabajo IA ya existe. |
| IaProcessingStarted | Ejecutador IA | processingJobId, attemptId | Historial y progreso interno. |
| IaProcessingCompleted | Publicación IA | processingJobId, attemptId, validationRunId | Historial, seguimiento y métricas. |
| ReviewDecided | Revisión IMP-019 | reviewId, decision APPROVE/OBSERVE/REJECT, state | Historial y métricas. OBSERVE origina WF-01 y REJECT WF-02. La razón visible se guarda en revisión/notificación, fuera del evento común. |
| RpaTaskQueued | Revisión IMP-019 | jobId, reviewId, state=PENDIENTE_REGISTRO | Trazabilidad. IMP-022 toma filas ya persistidas, sin reconstruir tareas desde eventos. |
| RpaClaimed | RPA | jobId, attemptId, mode REGISTER/RECONCILE | Historial y métricas. |
| RpaFailed / RpaUncertain | RPA o recuperación | jobId, attemptId, reasonCode | Historial y gestión de reintento. Solo motivos sanitizados. |
| RpaRetryRequested | RPA administración | jobId, mode | Historial. El estado de tarea se cambió en la misma transacción. |
| RpaRegistered | RPA | jobId, attemptId, externalCode | Historial y métricas. Origina WF-03. |

Campos terminados en Id son UUID, revisionNo y aggregateVersion enteros positivos, códigos y enums cadenas. Los hechos de corrección, intentos internos fallidos y conciliación sin transición pública se registran en auditoría con correlación. El flujo de eventos no da permiso para consultar recursos.

## Outbox y consumo

- En el commit que genera OBSERVE, REJECT o RpaRegistered se insertan evento, notificación y outbox. La notificación resuelve destinatario autorizado desde el expediente. Ante ausencia de contacto, el módulo registra FAILED y outbox HELD con motivo de falta de destinatario, sin intentar despachar. Esta condición no afecta la decisión ni el registro. El [modelo](../domain/data-model.md) admite destinatario nulo solo para este caso.
- El despachador toma una fila por CAS sin mantener transacción durante HTTP. Reproducciones llevan idéntico eventId y datos. El receptor deduplica antes del efecto. El contrato deriva una clave estable por envío lógico para Resend y la conserva entre despachos autorizados. Esta clave complementa la unicidad del evento y de la salida. Orden lógico por versión del expediente, sin depender de un orden de llegada HTTP. Un duplicado con cuerpo distinto se rechaza y se audita.
- Un cambio compatible agrega campos opcionales. Un cambio incompatible eleva schemaVersion. Los consumidores ignoran campos opcionales que no usan cuando la versión es conocida, validan semántica de los campos requeridos y reportan versión desconocida. No se requiere broker.
- Retención y eliminación de evidencia se aprueban antes de implementar. Mantener secretos, datos documentales y detalles de tercero fuera de eventos operativos.

[RPA](rpa-contract.md) · [n8n y Resend](notification-contract.md) · [OpenAPI](openapi.yaml)
