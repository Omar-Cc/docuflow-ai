# D14 — Ubicación canónica de decisiones arquitectónicas

| Campo | Registro |
|---|---|
| Identificador | D14 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D14. Decisión adicional aprobada en IMP-001.3. |

## Contexto

La ficha IMP-001 menciona docs/decisions y el esquema documental de §14 indica docs/architecture/adr/.

## Evidencia normativa

Roadmap §14 y ficha IMP-001. Convención documental autorizada en IMP-001.3, adicional a las once decisiones originales.

## Decisión

- Usar `docs/architecture/adr/` como ubicación canónica de los ADR.
- Conservar el registro preliminar como evidencia histórica y enlazar desde él los ADR canónicos. Mantener una sola fuente activa de decisiones.

## Alternativas consideradas

Usar docs/decisions o mantener dos registros activos.

## Consecuencias positivas

Cada decisión tiene una referencia canónica y se conserva el historial de aprobación.

## Consecuencias negativas

Los enlaces de planificación y handoffs deben dirigir a la ruta vigente cuando se consulten.

## Restricciones

Preservar el roadmap, sus extractos y el registro histórico. Documentar ajustes en el anexo complementario.

## Requisitos relacionados

Control documental de IMP-001, CA-IMP-001 y protocolo de §14. Sin RF o RNF propio.

## Unidades dependientes

IMP-001, IMP-002, IMP-004 y handoffs posteriores.

## Parámetros pendientes

Las etapas posteriores deben usar los ADR canónicos como entrada documental.

## Verificaciones requeridas

Comprobar unicidad por ID, enlaces desde el registro histórico y referencias del baseline y el handoff.

## Criterios de reconsideración

Cambio formal de la estructura documental, con preservación de enlaces e historial.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
