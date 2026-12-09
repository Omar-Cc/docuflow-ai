# D01 — Recuperación del procesamiento de IA

| Campo | Registro |
|---|---|
| Identificador | D01 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D01. Decisión original de §3 del roadmap. |

## Contexto

La figura 2 define el flujo público del expediente. La fuente exige persistir y recuperar el procesamiento documental. La figura dibuja recuperación para RPA y deja abierta la recuperación de IA.

## Evidencia normativa

Word §7.1, figura 2, y §§6, 10 y 15. Roadmap §3 D01 e IMP-013 como antecedentes de planificación.

## Decisión

- Conservar los 11 estados públicos de la figura 2. El fallo de IA queda visible en la tarea persistente y el expediente permanece en **En procesamiento IA** mientras se recupera.
- Separar el estado de las tareas IA del estado público y vincular la ejecución a su revisión e intento. Descartar resultados de intentos o revisiones obsoletos.
- Limitar los reintentos automáticos a fallos transitorios. Reservar el reintento manual al administrador.

## Alternativas consideradas

Retorno a **Presentado** tras fallo o incorporación de un estado público **Error IA**. Ambas opciones cambiarían la transición pública.

## Consecuencias positivas

El usuario puede distinguir un fallo recuperable y el sistema puede recuperar trabajo tras un reinicio sin reutilizar resultados obsoletos.

## Consecuencias negativas

La aplicación debe reconciliar el progreso público con los intentos persistentes y controlar el costo de los reintentos.

## Restricciones

Aplicar D02 para la vigencia de la revisión y D04 para la autorización administrativa. La decisión humana se conserva.

## Requisitos relacionados

RF-027. RNF-003, RNF-011, RNF-018.

## Unidades dependientes

IMP-002, IMP-013, IMP-014, IMP-017, IMP-018, IMP-031, IMP-032.

## Parámetros pendientes

IMP-002 define timeout, cantidad de reintentos, clasificación de errores, esperas y contrato de ejecución y progreso.

## Verificaciones requeridas

Probar agotamiento de reintentos, denegación a otros roles, reinicio durante un intento y rechazo de un resultado tardío. Casos previstos TC-10 y TC-12.

## Criterios de reconsideración

Evidencia de recuperación insuficiente o necesidad de cambiar el flujo público. Cualquier nuevo estado público requiere aprobación expresa.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
