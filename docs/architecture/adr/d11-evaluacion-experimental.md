# D11 — Metas y protocolo de evaluación

| Campo | Registro |
|---|---|
| Identificador | D11 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D11. Decisión original de §3 del roadmap. |

## Contexto

La fuente presenta seis metas académicas y dos de latencia. La detección por caso del §1.3 y el indicador de incumplimientos del §17.2 tienen denominadores distintos.

## Evidencia normativa

Word §§1.3, 10 y 17.2. Roadmap §§18–19 y GATE-08 en §15.

## Decisión

- Conservar las ocho metas: reducción del tiempo de revisión ≥ 50 %, exactitud de extracción ≥ 90 %, detección de casos con requisitos faltantes 100 %, éxito RPA ≥ 90 %, trazabilidad 100 %, aceptación SMTP ≥ 95 %, p95 de consultas ordinarias de API < 1 s y mediana de procesamiento de documento sencillo < 15 s.
- Preparar inicialmente 20 expedientes ficticios, 10 reembolsos y 10 adquisiciones. Definir resultados esperados antes de probar y cubrir escenarios positivos, negativos y de recuperación.
- Comparar procesos manual y asistido bajo condiciones documentadas. Medir por caso, por requisito faltante y por conjunto de incumplimientos. Medir falsos positivos y falsos negativos.
- Para la meta principal, un caso con faltantes se cuenta como correctamente detectado cuando se identifican todos sus faltantes esperados.
- Mantener las metas. Las desviaciones requieren evidencia, justificación y aceptación expresa conforme a los Quality Gates.

## Alternativas consideradas

Un único denominador para detección, una muestra sin resultados esperados o ajustes de metas posteriores a la medición.

## Consecuencias positivas

Distingue qué mide cada indicador y permite revisar los resultados contra datos esperados.

## Consecuencias negativas

Preparar evidencia comparable requiere tiempo y los resultados de la muestra inicial tienen alcance descriptivo.

## Restricciones

Fijar el protocolo completo antes de medir. D12 distingue estas metas de las capacidades y límites exigibles. La matriz de §19 orienta el diseño de escenarios.

## Requisitos relacionados

RNF-001, RNF-002, RNF-007, RNF-012, RNF-013. RF-012, RF-014, RF-020, RF-025, RF-028, RF-029, RF-031, RF-032.

## Unidades dependientes

IMP-029, IMP-032, IMP-034, IMP-035.

## Parámetros pendientes

Las unidades de evaluación precisan endpoints y carga, ambiente, modelo, definición de documento sencillo, ventanas de medición, denominadores secundarios, muestra efectiva y reporte de fallos. Cualquier desviación requiere aceptación expresa.

## Verificaciones requeridas

Revisar protocolo antes de ejecutar. Verificar resultados esperados, fuentes de evidencia y cálculo reproducible de los ocho indicadores. GATE-08 requiere su evaluación y revisión.

## Criterios de reconsideración

Solo una revisión aprobada de alcance o protocolo. Una desviación aceptada se documenta sin reducir la meta.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
