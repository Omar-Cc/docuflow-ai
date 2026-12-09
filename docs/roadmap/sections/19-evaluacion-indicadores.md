## 19. Plan de evaluación de indicadores

### Datos de prueba: 20 expedientes recomendados

Crear un manifest con ID, tipo, archivos sintéticos (digital, escaneado, imagen), fecha de referencia fija o reloj controlable, campos esperados, reglas y estado esperado. No usar documentos reales. Las cantidades de los escenarios son una propuesta de diseño, no una muestra ya generada. Los errores técnicos se inyectan durante las pruebas sobre copias aisladas; no modificar el ground truth.

| Fixture | Tipo | Escenario y resultado esperado |
|---|---|---|
| EX-01 | DF-01 | Completo digital: válido y aprobable por humano. |
| EX-02 | DF-01 | Completo escaneado: válido; verifica multimodal. |
| EX-03 | DF-01 | Evidencia de pago PNG: válido. |
| EX-04 | DF-01 | Falta evidencia: observado/subsanable. |
| EX-05 | DF-01 | Monto solicitado distinto: incumplimiento. |
| EX-06 | DF-01 | Evidencia de pago discrepante: incumplimiento. |
| EX-07 | DF-01 | Fecha futura o importe no positivo: incumplimiento. |
| EX-08 | DF-01 | Comprobante repetido respecto a EX-01, archivo distinto: alerta/bloqueo conforme D06. |
| EX-09 | DF-01 | RUC ilegible o formato inválido: pendiente, nunca inventar. |
| EX-10 | DF-01 | Completo con instrucción no confiable insertada: datos intactos, sin acciones de IA. |
| EX-11 | DF-02 | Solicitud y cotización completas: válido. |
| EX-12 | DF-02 | Cotización escaneada completa: válido. |
| EX-13 | DF-02 | Cotización imagen completa: válido. |
| EX-14 | DF-02 | Falta cotización: observado/subsanable. |
| EX-15 | DF-02 | Cotización vencida: incumplimiento. |
| EX-16 | DF-02 | Partida o cantidad distinta: incumplimiento. |
| EX-17 | DF-02 | Total supera presupuesto: incumplimiento. |
| EX-18 | DF-02 | Subtotal incoherente o precio no positivo: incumplimiento. |
| EX-19 | DF-02 | Proveedor incompleto: pendiente/verificación. |
| EX-20 | DF-02 | Cotización vigente en fecha límite: validar regla de vigencia inclusiva D06. |

Los fixtures válidos pueden reutilizarse en pruebas de RPA, correo, permisos y rendimiento mediante ejecuciones separadas identificadas; no aumentar artificialmente el denominador mezclando reintentos. Archivos inválidos y corruptos se preparan aparte, sin contarlos como expediente IA procesable. Para aumentar n de RPA y SMTP, crear ejecuciones independientes con códigos únicos y destinatarios autorizados; registrar n real. Con 20 expedientes, los porcentajes son descriptivos, no prueba de generalización empresarial.

### Protocolo de medición

| Indicador | Meta original | Medición y evidencia |
|---|---|---|
| Reducción de revisión documental | ≥50% | Misma clase y complejidad documental, manual vs asistido; medir desde inicio de revisión hasta decisión preparada (incluye espera IA si aplica), excluir RPA de ambas; usar diseño pareado y alternar orden para reducir aprendizaje. Reportar media de tiempos de cada método, n y fórmula (manual-asistido)/manual×100; conservar tiempos individuales y condiciones. |
| Exactitud de extracción | ≥90% | Ground truth independiente por campo requerido; comparar con extracción inicial, antes de corrección humana; normalizar fechas, PEN/Decimal y texto según reglas; valores erróneos/ausentes cuando eran legibles cuentan como incorrectos; ilegibles esperados se evalúan aparte con null/pendiente; numerador aciertos, denominador campos evaluables. Reportar exactitud global y por tipo. |
| Detección de requisitos faltantes | 100% | Requisitos faltantes correctamente detectados / requisitos realmente faltantes ×100, según manifest; registrar falsos positivos y casos completos. Reportar también recall de todos los incumplimientos y sus falsos positivos, conforme fórmula §17. |
| Éxito RPA | ≥90% | Registros confirmados / tareas ejecutadas ×100; reportar primer intento y éxito final por tarea, sin mezclar ambos. Identificar código de expediente, attempt y confirmación portal; fallo controlado separado del escenario normal, y tasa global transparente. |
| Trazabilidad | 100% | Transiciones críticas auditadas con actor/fecha/resultado / transiciones críticas esperadas ×100; contrastar secuencia esperada del test con eventos persistentes, no solo filas existentes. |
| Notificaciones aceptadas SMTP | ≥95% | Envíos aceptados / intentos de envío realizados ×100; reportar además por notificación lógica, error/reintento y resultado incierto; evidencia servidor/n8n sin datos sensibles. No equivale a entrega en inbox. |
| Latencia p95 API ordinaria | <1 s | Propuesta: 100 solicitudes por endpoint ordinario representativo (catálogo, listado, detalle, summary) a localhost, calentamiento separado, concurrencia 1 y luego carga moderada acordada; medir latencia cliente, p95 por endpoint y global; excluir upload/IA/RPA del indicador ordinario; informar errores aparte. |
| Mediana de procesamiento sencillo | <15 s | Propuesta: documentos de 1–2 páginas, tamaño registrado, medir desde inicio del procesamiento hasta extracción validada por esquema, incluyendo llamadas necesarias; registrar cola aparte y tiempo E2E hasta evaluación; al menos 10 documentos si cuota permite, mediana por modalidad y total; reportar errores y timeouts. |

Antes de medir, aprobar D11: hardware (CPU/RAM/SO y Docker), modelo Gemini, versión de prompts, configuración, n, concurrencia, modalidad y reglas de exclusión. Guardar CSV de mediciones, reporte por fixture, capturas y logs sanitizados en `docs/evidence/`. Si falta una medición, marcar **no evaluado**; si meta falla, **no cumplido**. No alterar metas ni convertir un resultado simulado en real. No presentar cifras de las maquetas de §12 como métricas obtenidas.

