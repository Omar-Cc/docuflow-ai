# D16 — Insumos para la revisión final de IMP-002

**Propuesta de revisión de solo lectura desde IMP-003.** La autorización D16 posterior mantiene IMP-001 cerrada y establece Resend como único proveedor de envío. Al inspeccionar el workspace, el ADR D16 canónico no estaba disponible. La formalización, reconciliación del contrato y edición de handoffs ajenos corresponden a Codex CLI. Este informe no aprueba las propuestas ni congela OpenAPI. [Baseline IMP-001](../../domain/imp-001-baseline.md) · [Handoff IMP-002](../../handoffs/IMP-002.md)

## Impacto selectivo pendiente de reconciliación

| Contrato o documento | Cambio requerido o preservación |
|---|---|
| `docs/domain/data-model.md` | Revisar campos SMTP de notifications y notification_attempts. Propuesta: ID externo de Resend separado de status de entrega, clave de idempotencia persistida cuando se adopte y evidencia de aceptación. Conservar las 22 tablas salvo justificación de diseño. |
| `docs/domain/state-machine.md` | Preservar los 11 estados públicos. Solo cambia la semántica del ciclo de notificación y de aceptación del proveedor. La recepción efectiva es evidencia distinta. |
| `docs/domain/authorization-matrix.md` | Conservar roles y ámbitos. n8n usa su identidad para el callback a DocuFlow y otra credencial exclusiva para enviar en Resend. |
| `docs/domain/business-rules.md` | Conservar reglas y cálculo. Actualizar en RN-019 las referencias operativas de correo al transporte autorizado. Mantener el antecedente de RF-025 sin presentarlo como un canal exigible tras D16. |
| `docs/domain/imp-001-baseline.md` | Añadir referencia a la modificación posterior autorizada. Conservar el historial de cierre y el texto de la fuente original. |
| `docs/contracts/openapi.yaml` | Preservar las 21 operaciones originales. Conciliar la descripción, esquema, ejemplos y errores de `POST /api/v1/notifications/{id}/result`. Candidato `providerMessageId` separado de estado de entrega, en lugar de `smtpReference`. Formalizar conforme a D13. |
| `docs/contracts/integration-events.md` | Mantener ReviewDecided y RpaRegistered, sobre y deduplicación interna. Cambiar la proyección de notificación y la evidencia de aceptación. |
| `docs/contracts/notification-contract.md` | D16 cambia el transporte de n8n a Resend API. Conservar WF-01/02/03, outbox, separación de estados y conciliación de incertidumbre. Un webhook público de entrega requeriría autorización según alcance. |
| `docs/contracts/environment-contract.md` | Retirar nombres operativos SMTP y registrar las seis variables autorizadas. Inyectar clave solo en n8n durante runtime. Mantener credenciales independientes de callbacks y el flujo GitHub/GHCR. |
| `docs/handoffs/IMP-002.md`, `docs/architecture/imp-001-ajustes-roadmap.md`, `docs/architecture/adr/README.md` | Documentar la decisión D16 y áreas afectadas sin actualizar retrospectivamente los resultados originales. Mantener separados aprobación, preflight y cierre. |
| IA, RPA y fuente histórica | Preservar esquemas DOC, API Gemini, contrato RPA atendido, decisión humana, reglas monetarias y el roadmap preservado. Añadir referencias de trazabilidad donde las necesite el propietario. |

## Ampliaciones de API sin aprobación implícita

La matriz retiene los grupos de IMP-002.1. Ninguna ampliación se activa por D16. [Matriz RBAC existente](../../domain/authorization-matrix.md) · [OpenAPI en revisión](../../contracts/openapi.yaml)

| ID | Método y ruta | Propósito y requisito | Permiso y consumidor | Recomendación |
|---|---|---|---|---|
| E01 | PATCH /api/v1/expedients/{id} | Editar campos adicionales de borrador, RF-005 | Solicitante propietario en BORRADOR, UI ingreso | Diferir hasta que haya campos mutables justificados. |
| E02 | GET /api/v1/expedients/{id}/documents | Metadatos y versiones autorizadas, RF-006/008/028 | Solicitante propio, revisor asignado y admin autorizado, UI custodia | Aprobar proyección filtrada y paginada. |
| E03 | GET /api/v1/expedients/{id}/processing | Progreso y error por revisión, RF-027, RNF-003/018 | Propio/asignado, admin según recurso, UI seguimiento | Aprobar o proyectar en detalle original. |
| E04 | GET /api/v1/expedients/{id}/extractions | Original, efectivo y evidencia, RF-016/017 | Revisor autorizado, UI revisión | Aprobar con revisión y permiso por documento. |
| E05 | GET /api/v1/expedients/{id}/notifications | Historial de resultado y conciliación, RF-026/027/028 | Roles humanos según recurso, UI seguimiento y administración | Aprobar o proyectar historial filtrado. D16 cambia el dato mostrado de aceptación. |
| E06 | GET /api/v1/rpa/jobs | Estado e intentos RPA, RF-023/027 | Admin con alcance operativo, bandeja RPA | Aprobar o mantener resumen en detalle. Excluir snapshot sensible. |
| E07 | GET/POST /api/v1/users y PATCH /api/v1/users/{id} | Alta y gestión administrativa, RF-033 | Admin, UI usuarios | Aprobar con DTO sin hashes y control de concurrencia. |
| E08 | PATCH /api/v1/expedients/{id}/assignment | Asignación y reasignación, RF-033/D04 | Admin autorizado, UI asignación | Aprobar versión esperada, razón y vista mínima. |
| E09 | GET /api/v1/audit | Consulta general para administrador, RF-028/RN-020/RNF-013 | Admin, UI auditoría | Aprobar filtros y ocultamiento de datos sensibles. |

Con E01 diferida, RF-005 se cubre con la creación persistente de BORRADOR por POST /api/v1/expedients, carga/versionado de documentos autorizados y recuperación por GET de detalle. Puede retomarse antes de presentar. Si se requieren nuevos metadatos editables, definir primero el campo y su permiso. Adjuntar o sustituir documentos conserva la operación original.

## Inventario lógico de 22 tablas a ratificar

Resumen del [modelo, ER y restricciones propuestos](../../domain/data-model.md). D16 afecta la representación del resultado de notificación y su prueba. Las columnas o restricciones que se añadan deben justificarse sin introducir otra modalidad de despacho.

| Tabla | Propósito y relación | Restricción o justificación principal |
|---|---|---|
| users | Identidad humana referenciada por expediente, asignación y decisión | Login normalizado único, rol vigente y cuenta activa, hashes protegidos. |
| procedure_types | Catálogo padre de expedientes y slots | PK de código DF-01/02 y evaluador configurado opcional. |
| procedure_requirements | Slots requeridos por tipo | PK tipo y clase, catálogo aplicable. |
| expedients | Expediente dueño de revisiones, estado y asignación | Código único, tipo y propietario por FK, estado válido y versión CAS. |
| documents | Archivo original versionado, ligado a expediente y slot | Versión por slot, almacenamiento único, restricciones de tamaño y páginas. |
| document_revisions | Instantánea de presentación/subsanación por expediente | Número único por expediente con historial inmutable. |
| revision_documents | Unión de revisión con documento exacto | Un documento por slot y FKs compuestas que preservan pertenencia. |
| processing_jobs | Trabajo IA durable por revisión | Una fila por revisión; punteros a intentos propios y estado interno. |
| processing_attempts | Ejecución IA, lease y expiración | Número único por trabajo, revisión y vigencia trazables. |
| extraction_results | Salida IA original por documento e intento | Un resultado por intento/documento y FKs alineadas a la revisión. |
| extraction_corrections | Cambios supervisados que preservan el original | Actor, secuencia y ruta de campo, historial anexado. |
| validation_runs | Corrida de reglas asociada a revisión y datos efectivos | Secuencia, instante y versión de reglas; importes en céntimos. |
| validation_results | Hallazgos por corrida | PK corrida/regla/sujeto y dominios de resultado. |
| reviews | Decisión humana fundamentada por corrida vigente | Una decisión final por revisión; razón en OBSERVE/REJECT. |
| automation_jobs | Tarea RPA nacida de aprobación | FK compuesta a aprobación, tarea única por revisión aprobada y expediente según la propuesta MVP. |
| automation_attempts | Claims y resultados RPA | Intento único por tarea/número y lease; confirmación externa trazable. |
| workflow_events | Eventos durables de expediente/revisión | ID único e inmutable, orden por versión de agregado. |
| notifications | Proyección de notificación por evento | Evento único, estado independiente y aceptación con evidencia del proveedor. Impacto D16. |
| notification_attempts | Trazabilidad de despachos y resultados | Intento único por notificación/número. Distinguir claves, entrega y aceptación. Impacto D16. |
| outbox | Publicación durable de la notificación | Una fila por evento, adquisición por CAS, incertidumbre retenida. |
| audit_logs | Actor, fecha, efecto y correlación | Auditoría anexada, detalles sanitizados e índices por recurso/correlación. |
| idempotency_requests | Historial de replay de operaciones REST internas | PK principal, operación y clave. Una misma huella reproduce controladamente. |

## Parámetros que deben aprobarse o condicionarse

| Bloque | Propuesta existente y alcance | Condición de revisión |
|---|---|---|
| Concurrencia HTTP y SQLite | UUID opaco y código público por expediente; versión CAS; ETag e If-Match en escrituras; 412 para versión obsoleta y 428 para precondición ausente. Ventana de idempotencia REST propuesta de 24 h, huella incluye recurso, versión y cuerpo. FK y UQ siguen vigentes tras el vencimiento. | Aprobable como contrato técnico tras revisar consumidores. WAL condicionado a evidencia de versión, volumen, concurrencia y recuperación. |
| D06 y documentos | Totales en céntimos INTEGER, Decimal de precisión ≥50 para operaciones intermedias; hasta 12 dígitos enteros y 6 decimales en cantidad/precio, 1000 partidas propuesto. ROUND_HALF_UP final y tolerancia inclusiva de 1 céntimo solo en reglas autorizadas. Límite aprobado 10 MB y 10 páginas, representación técnica propuesta de 10 000 000 bytes. | Aprobable como representación si se preserva D06. Nuevas reglas de negocio requieren autorización. |
| IA | **45 s** por llamada, **120 s** de presupuesto por intento, **150 s** de lease. Dos reintentos automáticos candidatos con esperas 5/20 s. | Propuesta revisable. Selección efectiva del modelo, cuota y comportamiento de Structured Outputs dependen de evidencia de IMP-003. |
| RPA | **30 s** por acción/navegación, **120 s** de presupuesto operativo, **180 s** de lease. **10 s** para responder el resultado. | Propuesta revisable. Prueba real de Robot, extensión, licencia, portal y conciliación en INT/E2E. |
| Outbox | **10 s** de timeout HTTP, **30 s** de lease de salida, **120 s** de espera de resultado. Hasta tres despachos candidatos solo cuando no hubo efecto comprobado. | Propuesta revisable tras comprobar terminación del workflow, comportamiento del webhook y Resend. Nunca reenvío ciego por incertidumbre. |
| Identidades y dirección | UiPath → backend: UIPATH_API_TOKEN para claim/result. Backend → n8n: N8N_WEBHOOK_URL y credencial de ingreso propuesta N8N_WEBHOOK_TOKEN. n8n → backend: N8N_API_TOKEN propuesto para callback. n8n → Resend: RESEND_API_KEY para envío, excluida de frontend y backend. | Separación de direcciones aprobable en diseño. Confirmar mapeo, secreto de webhook ausente en inventario y alcance de la clave en el entorno. |
| Resend | n8n POST /emails bajo HTTPS/443 con remitente, destinatario y clave de idempotencia. ID externo de aceptación y estado de entrega separados. Preservar WF-01/02/03. | D16 ya aprobó el proveedor. Forma exacta del callback, nombre de campos y estrategia de conciliación requieren revisión. Remitente, cuota y permiso real pendientes. |

Idempotencia REST aplica a un principal, operación, recurso y huella de solicitud. La idempotencia **de Resend** reutiliza durante una ventana documentada de 24 h la misma clave y el mismo payload para el envío lógico. La **unicidad persistente** controla revisiones, tareas, eventos/notificaciones e intentos incluso tras vencer ambas ventanas. Una respuesta incierta requiere conciliación. Ninguno de esos mecanismos autoriza un segundo correo en IMP-003.3. [Idempotencia oficial Resend](https://resend.com/docs/dashboard/emails/idempotency-keys)

## Procedimiento pendiente de T-IMP-002

Ejecutar después de reconciliar D16 y antes de congelar contratos. Usar una carpeta de verificación o un entorno virtual aislado autorizados, sin herramientas globales ni cambios a dependencias definitivas. Si faltan los validadores, registrar **NOT VERIFIED** y acordar una versión local para revisión.

1. **OpenAPI 3.1.** Usar un validador 3.1 como `openapi-spec-validator docs/contracts/openapi.yaml` desde el entorno autorizado. Comparar los 21 pares del Word con paths. Las propuestas E01–E09 quedan en el inventario de revisión. Validar que cada path parameter sea requerido, todos los refs resuelvan, seguridad HTTP y errores concuerden y que los ejemplos no se traten como endpoints reales.
2. **JSON Schema y ejemplos.** Cargar el archivo OpenAPI en JSON compatible o con lector YAML autorizado. Resolver refs locales en el contexto raíz OpenAPI. Con `jsonschema.Draft202012Validator.check_schema`, revisar los seis esquemas de IA en Draft 2020-12 y aplicar `Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(instance)` a clasificación y cada extracción de `examples.json`. Validar además cada ejemplo request/response contra su esquema ya resuelto. Incluir negativos de tipo, campo ausente, null, clave adicional, autorización cruzada, versión obsoleta y callback incoherente. Las reglas que dependen de actor, persistencia o revisión llevan prueba de consumidor/servicio por separado.
3. **Structured Outputs.** Elaborar una proyección del subconjunto admitido por el modelo y comparar su estructura con los esquemas DOC internos. Mantener Pydantic como control autoritativo para condiciones de dominio. Validar estáticamente que se conserva el significado de null, campos requeridos y evidencia por JSON Pointer. El smoke PDF/PNG autorizado prueba disponibilidad y estructura básica; corroborar posteriormente los esquemas completos con el modelo seleccionado y una autorización de llamadas posterior.
4. **Mermaid.** Extraer el bloque `erDiagram` de `docs/domain/data-model.md` a un archivo temporal. En el entorno autorizado con Mermaid CLI, ejecutar `mmdc -i <er-temporal.mmd> -o <er-temporal.svg>`. Inspeccionar las cardinalidades y comparar cada relación con las FKs y claves únicas del modelo. Conservar evidencia sanitizada.
5. **Consumidores y coherencia.** Generar inventarios de método/ruta, esquema, roles, estados y eventos. Comparar versión de ambos consumidores, códigos HTTP, casos de idempotencia y campo de aceptación Resend entre endpoint, modelo, estados, eventos y RBAC. Confirmar la creación atómica de tarea en IMP-019 y que IMP-022 gestione la tarea existente. Un contrato estático puede revisarse antes de implementar. Ejecutar pruebas E2E de concurrencia, rollback, UiPath, n8n y entrega de correo en unidades posteriores con servicios y autorización.
6. **Cierre de revisión.** Guardar versión de herramientas, salida, fallos y resultados. Repetir `scripts/verify_roadmap.py`, actualizar la matriz de decisiones con las elecciones del responsable y dejar la congelación para aprobación expresa. IMP-002, IMP-004 y GATE-00 conservan su estado actual.

[OpenAPI 3.1](https://spec.openapis.org/oas/v3.1.0) · [Structured Outputs](https://aistudio.google.com/docs/structured-output) · [Resend Email API](https://resend.com/docs/api-reference/emails/send-email)
