# D05 — Idempotencia y confirmación del registro RPA

| Campo | Registro |
|---|---|
| Identificador | D05 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D05. Decisión original de §3 del roadmap. |

## Contexto

El portal controla duplicados por código de expediente. Un registro puede quedar confirmado en el portal aunque DocuFlow pierda el resultado de un intento.

## Evidencia normativa

Word §§7.1, 8.1, 14.1 y 15. Roadmap §3 D05 y fichas IMP-021 a IMP-023.

## Decisión

- Usar credenciales técnicas separadas para UiPath y n8n.
- Tomar cada tarea con claim atómico, lease e identificador de intento. Rechazar resultados de intentos obsoletos y prevenir registros duplicados.
- Conciliar por código único del expediente antes de repetir un registro incierto. Declarar **Registrado** únicamente con confirmación real del portal legacy. Mantener la aprobación si falla RPA.

## Alternativas consideradas

Credenciales compartidas, claim sin exclusividad o reintento inmediato tras perder una respuesta.

## Consecuencias positivas

Una tarea tiene un intento vigente identificable y la conciliación recupera confirmaciones sin repetir el registro.

## Consecuencias negativas

Requiere gestionar expiración, resultados tardíos y conciliación entre sistemas.

## Restricciones

UiPath atendido usa la interfaz del portal. IMP-022 gestiona la tarea creada por IMP-019 conforme a D02. El reintento administrativo sigue la matriz del Word.

## Requisitos relacionados

RF-020, RF-021, RF-022, RF-023. RN-015, RN-016, RN-017, RN-018, RN-020. RNF-011, RNF-013, RNF-017, RNF-018.

## Unidades dependientes

IMP-002, IMP-003, IMP-019, IMP-021, IMP-022, IMP-023, IMP-026, IMP-032.

## Parámetros pendientes

IMP-002 define contratos de claim, resultado, reintento, prueba de confirmación, parámetros temporales y tratamiento de resultados tardíos.

## Verificaciones requeridas

IMP-003 comprueba disponibilidad de UiPath atendido y su entorno. Verificar luego claim concurrente, credenciales, resultado obsoleto y pérdida de confirmación real. Casos previstos TC-16 a TC-18.

## Criterios de reconsideración

Cambio aprobado del mecanismo de integración con el portal o imposibilidad demostrada de recuperar confirmaciones por código.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
