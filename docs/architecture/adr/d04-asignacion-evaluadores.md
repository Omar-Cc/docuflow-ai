# D04 — Asignación y reasignación de expedientes

| Campo | Registro |
|---|---|
| Identificador | D04 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D04. Decisión original de §3 del roadmap. |

## Contexto

Los roles y sus permisos están definidos. La fuente exige gestionar asignaciones y deja abierta la gestión de trámites sin evaluador activo.

## Evidencia normativa

Word §6, matriz de permisos, y §§8–9. Roadmap §3 D04 y fichas IMP-010 e IMP-027.

## Decisión

- Asignar por tipo de trámite mediante un evaluador activo configurado. Conservar sin asignación el expediente cuando no exista un evaluador activo y permitir que el administrador lo identifique.
- Permitir al administrador asignar, reasignar y evaluar conforme a los permisos vigentes. Auditar las reasignaciones. Mantener la propiedad del expediente como límite de acceso del solicitante.

## Alternativas consideradas

Asignación enteramente manual o reparto automático por carga.

## Consecuencias positivas

La asignación ordinaria es predecible y el ingreso puede continuar sin evaluador activo.

## Consecuencias negativas

Los expedientes sin asignación requieren intervención administrativa y seguimiento.

## Restricciones

La ausencia de asignación es una condición del expediente dentro de los 11 estados públicos. El MVP queda sin registro público y sin balanceo automático.

## Requisitos relacionados

RF-002, RF-033. RN-003, RN-020. RNF-004, RNF-013.

## Unidades dependientes

IMP-002, IMP-008, IMP-010, IMP-018, IMP-019, IMP-020, IMP-027, IMP-032.

## Parámetros pendientes

IMP-002 precisa el punto de asignación, visibilidad administrativa y elegibilidad de reasignación dentro de la matriz aprobada. Una ampliación de permisos requiere decisión expresa.

## Verificaciones requeridas

Probar asignación con evaluador activo, ausencia de evaluador, recuperación manual, acceso por recurso y actor de una reasignación. Caso previsto TC-21.

## Criterios de reconsideración

Cambio aprobado de la matriz de roles o evidencia de que la asignación configurada no permite sostener el flujo académico.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
