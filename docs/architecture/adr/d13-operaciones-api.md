# D13 — Preservación de las operaciones API originales

| Campo | Registro |
|---|---|
| Identificador | D13 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D13. Decisión adicional aprobada en IMP-001.3. |

## Contexto

El Word enumera 21 operaciones iniciales. El roadmap conserva esa base y sugiere operaciones adicionales.

## Evidencia normativa

Word §15, inventario de métodos y rutas. Roadmap §3 y ficha IMP-002. Decisión adicional a las once originales.

## Decisión

- Preservar los 21 pares método y ruta de la especificación. Mantener GET /health y GET /metrics fuera de /api/v1.
- Justificar y documentar toda operación adicional y someterla a aprobación durante IMP-002. Las propuestas de ampliación tienen su propio requisito de aprobación.

## Alternativas consideradas

Mover las rutas operativas al prefijo general o incorporar en bloque los endpoints sugeridos por el roadmap.

## Consecuencias positivas

Se conserva el inventario de referencia para clientes, integraciones y monitoreo.

## Consecuencias negativas

Los cambios para funcionalidades adicionales requieren revisión de contrato y aprobación explícita.

## Restricciones

Esta decisión fija método y ruta de la base. Los contratos de payload, error y autorización se elaborarán en IMP-002.

## Requisitos relacionados

RF-001 a RF-028 según la operación aplicable, RF-029, RF-031. RNF-012.

## Unidades dependientes

IMP-002, IMP-005, IMP-008, IMP-010, IMP-011, IMP-013, IMP-019, IMP-022, IMP-024, IMP-028, IMP-029, IMP-032.

## Parámetros pendientes

IMP-002 inventaría las operaciones en OpenAPI, precisa payloads y controles y presenta para aprobación las ampliaciones justificadas.

## Verificaciones requeridas

Comparar método y ruta de OpenAPI con las 21 operaciones del Word y exigir evidencia de aprobación de cada añadido.

## Criterios de reconsideración

Ruptura de compatibilidad o ampliación de API autorizada explícitamente por el responsable.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
