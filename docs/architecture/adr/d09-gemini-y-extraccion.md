# D09 — Gemini y extracción documental verificable

| Campo | Registro |
|---|---|
| Identificador | D09 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D09. Decisión original de §3 del roadmap. |

## Contexto

El Word asigna a Gemini clasificación y extracción, y a Pydantic la validación de estructura. DOC-R01 tiene campos exigidos sin extractor específico en la tabla de prompts.

## Evidencia normativa

Word §§2.1, 7 y 13, RN-007 a RN-012 y RNF-007/017. Roadmap §2 A05 y §3 D09.

## Decisión

- Usar Google Gemini API como único proveedor de IA. Mantener el modelo configurable y seleccionarlo después del preflight de IMP-003.
- Procesar datos ficticios o sintéticos. Usar esquemas por clase, Structured Outputs, validación Pydantic y prompts versionados. Aportar evidencia por campo cuando esté disponible y representar desconocidos con null y pendiente de verificación.
- Incorporar `reimbursement-request-extractor.v1` para DOC-R01.
- Tratar documentos como datos no confiables. La IA interpreta documentos y redacta explicaciones dentro de su función. Las reglas deterministas y la decisión humana conservan su autoridad.

## Alternativas consideradas

Modelo fijo antes del diagnóstico, esquema genérico, proveedor alternativo o inferir valores que falten en los documentos.

## Consecuencias positivas

Las extracciones se pueden validar y rastrear por clase, modelo, prompt y evidencia.

## Consecuencias negativas

Los esquemas por clase requieren mantenimiento. Disponibilidad, cuota y capacidades del modelo condicionan la integración.

## Restricciones

La IA no aprueba expedientes ni modifica reglas deterministas. El texto del documento nunca es una instrucción del sistema.

## Requisitos relacionados

RF-009, RF-010, RF-011, RF-015, RF-016, RF-017. RN-007, RN-008, RN-009, RN-010, RN-011, RN-012. RNF-007, RNF-017.

## Unidades dependientes

IMP-002, IMP-003, IMP-014, IMP-017, IMP-018, IMP-031, IMP-032, IMP-034.

## Parámetros pendientes

IMP-002 define los esquemas, el formato de evidencia, el versionamiento y los errores. La selección definitiva del modelo depende de IMP-003.

## Verificaciones requeridas

IMP-003 verifica acceso, disponibilidad, tipos de entrada, Structured Outputs y cuota con evidencia sintética autorizada. En integración, verificar los cinco documentos, faltantes y contenido no confiable. Casos previstos TC-06/07/10/11.

## Criterios de reconsideración

Disponibilidad o cuota insuficiente del modelo. Un cambio de proveedor requiere nueva autorización.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
