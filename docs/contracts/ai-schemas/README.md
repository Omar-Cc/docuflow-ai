# Contrato interno de clasificación y extracción

**Contrato 1.0.0 · Ratificado en IMP-002.3.** [Word §§2, 7 y 13](../../source/Info%20del%20proyecto.docx) · [D01](../../architecture/adr/d01-procesamiento-ia.md) · [D09](../../architecture/adr/d09-gemini-y-extraccion.md) · [Reglas](../../domain/business-rules.md)

| Artefacto | Función |
|---|---|
| [Clasificación](classification-result.schema.json) | Clase prevista o null con motivo y evidencia disponible. |
| [DOC-R01](doc-r01.schema.json) | Solicitud de reembolso. Usa reimbursement-request-extractor.v1. |
| [DOC-R02](doc-r02.schema.json) | Comprobante, identidad comercial y total. |
| [DOC-R03](doc-r03.schema.json) | Evidencia de pago, importe y referencia. |
| [DOC-C01](doc-c01.schema.json) | Solicitud de adquisición con partidas. |
| [DOC-C02](doc-c02.schema.json) | Cotización, vigencia, identidad, partidas y ajustes explícitos. |
| [Ejemplos](examples.json) | Fixtures sintéticos de clasificación y las cinco extracciones. El modelo es un marcador de prueba. |

## Interfaz interna

El coordinador entrega una solicitud de clasificación o extracción a un puerto de procesamiento documental. Se identifica por revisionId, documentId, attemptId, clase esperada cuando exista, tipo de archivo, entrada de bytes desde custodia o texto con separación de páginas, modelo configurado y versión de prompt. El contexto contiene solo datos necesarios y se trata como no confiable. El dominio carece de tipos de transporte o del SDK. El adaptador traduce entradas de archivo, Structured Outputs y errores del proveedor a un resultado interno.

En éxito el clasificador devuelve su esquema. Si la clase observada contradice el slot, conservar evidencia como discrepancia para evaluación y evitar asociar una extracción incompatible. Si es desconocida, dejarla pendiente. La extracción válida se normaliza con Pydantic y el esquema correspondiente. Solo se publica si revisión e intento siguen vigentes. Se conserva salida normalizada original antes de aplicar cualquier corrección humana. Gemini es el único proveedor.

El modelo inicial ratificado en A10 es `gemini-3.1-flash-lite`, priorizando thinking `minimal`, bajo consumo, Structured Outputs y cuota gratuita. Las pruebas locales de Pydantic comprueban el control local. La evidencia posterior de IMP-003.3 registra dos respuestas HTTP 200, con ese modelo efectivo y validación estructurada de PDF y PNG sintéticos, usando un esquema mínimo. Quedan pendientes las pruebas de exactitud, rendimiento, cuota efectiva del proyecto y compatibilidad de los esquemas DOC completos en IMP-014. Mantener modelo configurable, thinking level inicial MINIMAL y cuotas gratuitas autorizadas, con Gemini como único proveedor y sin fallback. [Evidencia Gemini](../../evidence/IMP-003/gemini.md)

- `data` contiene todas las claves de su clase y null para desconocidos. `unknownFields` referencia mediante JSON Pointer cada null relevante, con motivo verificable. Para una partida se usa, por ejemplo, `/items/0/unitPrice`. No marcar como desconocido un campo no nulo. `NOT_APPLICABLE` identifica ausencia sin inventar cero. Regla de revisión humana y cálculo se decide en el backend.
- `fieldEvidence` indexa datos por JSON Pointer relativo a `data`. La página empieza en 1, incluso en imágenes de una página. Pydantic o la validación del dominio verifican que el puntero exista, que la página no exceda el archivo real y que la evidencia pertenezca al documento. Un valor sin sustento se marca pendiente. Fragmentos son opcionales, acotados y protegidos como el original.
- Los totales se normalizan a cadenas con dos decimales, con signo admitido para detectar valores no conformes. Cantidades y precios unitarios mantienen decimales intermedios según el modelo. Los identificadores se conservan como cadenas. El esquema admite una moneda observada distinta de PEN para que la regla detecte el incumplimiento.
- Metadatos doc/revisión/intento, modelo, versión del esquema y prompt son fijados por el coordinador y el adaptador. El proveedor genera solo el resultado de clasificación o datos/evidencia, no identidades ni instrucciones ejecutables. El subconjunto de Structured Outputs soportado se verifica en preflight. Validación local Pydantic y controles referenciales son autoritativos.

### Proyección al proveedor

Para clasificación se proyectan solo `documentType`, `reason` y `evidence`. Para extracción se proyectan `data`, `fieldEvidence` y `unknownFields`. El adaptador añade el sobre de identidad y versiones antes de validar el contrato interno. En la proyección se conservan tipos, enums, propiedades y obligatoriedad, mapas con `additionalProperties`, límites de arrays o números y formatos de fecha compatibles. La unión de un tipo y null se expresa como una lista de tipos, preservando la clave en `required`. Los límites de texto, patrones, `propertyNames`, restricciones de metadatos y condiciones `if/then/else` se comprueban con el contrato interno y Pydantic. Así, los punteros, formatos monetarios y consistencia del motivo de clasificación conservan su validación local.

Los seis contratos internos Draft 2020-12 permanecen como referencia. La revisión de la proyección es estática. El smoke anterior del esquema mínimo y la compatibilidad real de los esquemas DOC completos son evidencias distintas. [Subconjunto documentado](https://aistudio.google.com/docs/structured-output#json-schema-support)

## Fallos normalizados

| Clase de fallo | Señal contractual |
|---|---|
| Proveedor temporal, timeout, 429, 5xx recuperable | Código sanitizado TRANSIENT_PROVIDER o TIMEOUT, retryable=true, retryAfterSeconds cuando aplique. |
| Credencial inválida, entrada incompatible, salida inviable | AUTH_CONFIGURATION, INVALID_DOCUMENT o INVALID_OUTPUT, retryable=false salvo clasificación transitoria documentada. |
| Revisión o intento obsoleto | STALE_ATTEMPT, sin publicar datos y sin avanzar estados con el resultado. |

El fallo se liga al intento persistente y conserva la correlación, clase, modelo y versiones. El ciclo y tiempos iniciales figuran en [máquina de estados](../../domain/state-machine.md). Los ejemplos no representan respuestas simuladas de un servicio en ejecución.
