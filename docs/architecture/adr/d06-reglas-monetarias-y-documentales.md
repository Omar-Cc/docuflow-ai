# D06 — Políticas monetarias y documentales de DF-01 y DF-02

| Campo | Registro |
|---|---|
| Identificador | D06 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D06. Decisión original de §3 del roadmap. |

## Contexto

Las validaciones necesitan reglas precisas de importes, partidas, duplicidad y vigencia. DOC-C01 carece de partidas en su lista original de datos. RN-R06 exige alertar por reutilización.

## Evidencia normativa

Word §§2, 8.2, 8.3, 8.4 y 9. Roadmap §3 D06, fichas IMP-015/016 y escenario EX-08 de §19 como antecedentes.

## Decisión

- **Importes.** Usar PEN como única moneda y Decimal con dos decimales y ROUND_HALF_UP. Comparar importes finales con los impuestos aplicables y considerar los descuentos expresamente consignados. Conservar como desconocidos los datos de impuestos, descuentos u otros campos que no consten. El MVP opera sin conversiones monetarias.
- **Tolerancia.** Aplicar tolerancia inclusiva de S/ 0.01 a la consistencia de RN-R02, RN-R03 y RN-C06. Mantener valores positivos y aplicar el tope presupuestario de RN-C04 sin esa tolerancia.
- **Documentos.** Admitir un comprobante por reembolso y una cotización por adquisición. Incorporar las partidas necesarias en DOC-C01, el documento existente.
- **Productos.** Comparar SKU cuando sea fiable en ambos documentos. En su ausencia, comparar nombre y unidad normalizados. Normalizar mayúsculas, minúsculas y espacios preservando el significado. Consolidar partidas repetidas solo cuando producto y unidad sean inequívocos. Enviar sustituciones, coincidencias parciales, conversiones de unidades y otras coincidencias ambiguas a revisión humana.
- **Duplicidad.** Usar SHA-256 para archivos idénticos y RUC, tipo de comprobante, serie y número como clave comercial normalizada si está completa. Buscar en otros expedientes presentados, excluyendo el propio y sus revisiones. Distinguir pendientes, rechazados, aprobados y registrados. Los campos incompletos o ilegibles generan indicios. Mantener la alerta de RN-R06 y exigir revisión humana documentada. Un bloqueo automático por duplicidad requiere nueva aprobación expresa.
- **Vigencia.** Evaluar en el momento de emitir la decisión humana. El vencimiento es inclusivo en America/Lima.

## Alternativas consideradas

Comparar importes antes de impuestos, admitir conversiones, usar solo el hash, bloquear automáticamente duplicados confirmados o decidir vigencia únicamente al presentar.

## Consecuencias positivas

Los resultados monetarios se pueden reproducir y el motor puede comparar partidas y conservar evidencia de posibles reutilizaciones.

## Consecuencias negativas

La revisión humana debe resolver coincidencias ambiguas y la implementación debe manejar precisión intermedia y datos incompletos.

## Restricciones

Políticas ficticias del prototipo, sin consultas SUNAT ni requisitos tributarios externos. Mantener los documentos obligatorios de ambos trámites y la decisión humana. Los faltantes obligatorios siguen sujetos a RN-011.

## Requisitos relacionados

RF-012, RF-013, RF-014, RF-017, RF-018. RN-008, RN-009, RN-011, RN-012, RN-020. RN-R01, RN-R02, RN-R03, RN-R04, RN-R05, RN-R06, RN-R07, RN-R08. RN-C01, RN-C02, RN-C03, RN-C04, RN-C05, RN-C06, RN-C07.

## Unidades dependientes

IMP-002, IMP-010, IMP-014, IMP-015, IMP-016, IMP-017, IMP-019, IMP-032, IMP-034.

## Parámetros pendientes

IMP-002 define esquemas, representación monetaria, precisión intermedia, cálculo de partidas, serialización de la clave y correspondencia técnica con estados existentes. Una interpretación adicional que cambie elegibilidad, identidad comercial o tratamiento de casos requiere aprobación funcional.

## Verificaciones requeridas

Probar S/ 0.01 inclusive y diferencias mayores, límites de positividad y presupuesto, impuestos y descuentos consignados, partidas repetidas, documentos sin serie, mismo expediente excluido, distintos estados y vencimiento en Lima. Casos previstos TC-08/09 y EX-08/20.

## Criterios de reconsideración

Ampliación de moneda o cardinalidad, equivalencias automáticas, cambio de severidad de duplicidad o nuevas políticas tributarias.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
