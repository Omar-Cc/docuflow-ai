# D02 — Revisión documental y aprobación atómica

| Campo | Registro |
|---|---|
| Identificador | D02 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D02. Decisión original de §3 del roadmap. |

## Contexto

La aprobación se basa en información corregible y en documentos sujetos a subsanación. El roadmap asignaba a IMP-022 el consumo de la aprobación para iniciar la cola RPA.

## Evidencia normativa

Word §7.1, figura 2, §§8.1 y 11, figura 3. Roadmap §3 D02 y fichas IMP-019, IMP-022 e IMP-023.

## Decisión

- Crear revisiones documentales inmutables en cada presentación y subsanación. Conservar la extracción original y registrar las correcciones humanas en una capa separada. Revalidar los datos efectivos antes de decidir.
- Persistir en una misma transacción SQLite la aprobación, las transiciones **Aprobado** y **Pendiente de registro**, sus eventos y una única tarea RPA vinculada a la revisión aprobada. Conservar ambas transiciones en auditoría.
- IMP-019 crea la tarea durante la transacción de aprobación. Su estructura mínima de persistencia debe existir antes o durante IMP-019. IMP-022 gestiona las tareas existentes sin recrearlas. IMP-023 ejecuta la automatización después de confirmarse la transacción.

## Alternativas consideradas

Expediente mutable con historial de cambios y generación diferida de la tarea mediante un consumidor del evento. La segunda opción dejaría un intervalo en el que existe aprobación sin tarea.

## Consecuencias positivas

La aprobación queda vinculada a la evidencia evaluada y se evita perder o duplicar la tarea por un fallo entre escrituras.

## Consecuencias negativas

El caso de uso de aprobación depende de que existan la persistencia mínima de la tarea y un límite transaccional compartido.

## Restricciones

Solo se aprueba por decisión humana con requisitos obligatorios satisfechos. Controlar concurrencia sobre la revisión vigente. Mantener las operaciones de red fuera de la transacción conforme a D08.

## Requisitos relacionados

RF-017, RF-018, RF-019, RF-020, RF-028. RN-006, RN-010, RN-011, RN-012, RN-013, RN-014, RN-015, RN-017, RN-020. RNF-013.

## Unidades dependientes

IMP-002, IMP-011, IMP-013, IMP-017, IMP-019, IMP-020, IMP-022, IMP-023, IMP-024, IMP-032.

## Parámetros pendientes

IMP-002 define identidad de revisión, unicidad de tarea, control de concurrencia, esquema mínimo, eventos y límite transaccional. La preparación de la persistencia debe quedar en el plan de IMP-019 o en su base previa.

## Verificaciones requeridas

Probar rollback conjunto, dos decisiones concurrentes, subsanación posterior al cálculo de resultados, una sola tarea y ausencia de consumo de una transacción sin confirmar. Casos previstos TC-12 a TC-17.

## Criterios de reconsideración

Una arquitectura aprobada con persistencia distribuida o evidencia de que la transacción SQLite no satisface la integridad requerida.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
