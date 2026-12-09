# D07 — Despacho durable de notificaciones

| Campo | Registro |
|---|---|
| Identificador | D07 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D07. Decisión original de §3 del roadmap. |

## Contexto

n8n ejecuta workflows de observación, rechazo y registro confirmado. El resultado de correo puede perderse después de la entrega al servidor SMTP.

## Evidencia normativa

Word §§7.1, 8.1, 14.2, figura 6, y 15. Roadmap §3 D07 e IMP-024.

## Decisión

- Aplicar Transactional Outbox en SQLite y mantener el ciclo de vida de la notificación separado del expediente.
- Hacer idempotente el despacho por identificador de evento. Conciliar resultados inciertos y suspender su reenvío automático.
- Registrar aceptación por SMTP como resultado de transporte. La recepción efectiva en bandeja es una observación distinta.

## Alternativas consideradas

Envío síncrono en la transacción administrativa o reenvío automático de todo resultado incierto.

## Consecuencias positivas

Los eventos son recuperables y un fallo de correo deja intacta la decisión administrativa.

## Consecuencias negativas

La aplicación debe conservar intentos y conciliar casos sin resultado. La deduplicación del despacho no garantiza una única recepción.

## Restricciones

Mantener WF-01, WF-02 y WF-03 y el SMTP real previstos. Usar las credenciales técnicas de D05 y realizar red fuera de la transacción conforme a D08.

## Requisitos relacionados

RF-024, RF-025, RF-026, RF-028. RN-019, RN-020. RNF-011, RNF-013, RNF-017, RNF-018.

## Unidades dependientes

IMP-002, IMP-003, IMP-024, IMP-025, IMP-026, IMP-029, IMP-032, IMP-034.

## Parámetros pendientes

IMP-002 define correlación, contrato de resultado, deduplicación y criterio operativo de conciliación conforme a la política aprobada.

## Verificaciones requeridas

Probar callback perdido, rechazo SMTP, reintento seguro, evento repetido y persistencia tras reinicio. Obtener evidencia real en las unidades de integración autorizadas. Casos previstos TC-19/20.

## Criterios de reconsideración

Cambio de canal o evidencia de que el mecanismo no permite distinguir resultados inciertos con la trazabilidad prevista.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
