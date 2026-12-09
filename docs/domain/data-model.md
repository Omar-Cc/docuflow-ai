# Modelo de dominio y datos

**Contrato 1.0.0 · Ratificado en IMP-002.3.** [Word §§2, 6–11 y 15](../source/Info%20del%20proyecto.docx) · [ADR aprobados](../architecture/adr/README.md) · [Máquina de estados](state-machine.md) · [OpenAPI](../contracts/openapi.yaml)

## Dominio, responsabilidades y propiedad

| Entidad o valor | Propósito y cardinalidad | Propietario de escritura |
|---|---|---|
| Usuario y rol | Un usuario humano tiene un rol vigente. Un solicitante posee 0..N expedientes. Un evaluador autorizado puede recibir 0..N. Estado activo y autorización se consultan por solicitud. | Identidad |
| Tipo y requisito documental | DF-01 tiene tres clases y DF-02 dos. Cada clase define un slot requerido de su tipo. El tipo puede configurar 0..1 evaluador activo. | Catálogo |
| Expediente | Tiene un solicitante y un tipo, 0..1 asignación actual, código público único y versión. Registrar la ausencia de asignación como condición del expediente. | Expedientes y revisión, según transición |
| Documento y revisión | Un archivo versionado ocupa un slot. Cada presentación fija 1 revisión incluso sin archivos. Una revisión apunta a 0..N documentos exactos, máximo uno por slot. Los originales y revisiones son inmutables. | Custodia y presentación |
| Trabajo IA, intento y extracción | Cada revisión tiene 1 trabajo desde su presentación. El trabajo tiene 0..N intentos y cada documento puede producir 0..N extracciones históricas asociadas a esos intentos. Solo los resultados del intento publicado son efectivos inicialmente. | Procesamiento IA |
| Corrección, validación y decisión | Una extracción admite 0..N correcciones anexadas. Una revisión puede tener 0..N corridas de validación, cada una con 0..N hallazgos, y 0..1 decisión humana final. | Revisión y motor de reglas |
| Tarea y ejecución RPA | Una aprobación genera exactamente 1 tarea. Una tarea tiene 0..N intentos, con máximo uno vigente. El portal posee el registro externo por código único y devuelve su confirmación. | IMP-019 crea, IMP-022 gestiona, portal confirma |
| Evento, outbox y notificación | El evento de negocio es inmutable. Un evento notificable tiene 1 entrega durable y 1 notificación con 0..N intentos. El correo tiene ciclo independiente. | Módulo emisor crea evento y salida, notificaciones despacha |
| Auditoría | 0..N operaciones por expediente y operaciones globales. Actor humano, servicio o proceso interno, fecha y resultado. | Operación dueña, dentro de su transacción |
| Valores e identificadores | UUID opacos estables, código público generado por servidor, UTC para instantes, fecha ISO para documentos, `America/Lima` cuando la regla lo indica, hash SHA-256, importes PEN, versión de concurrencia e IDs de eventos e intentos. ID público y clave de almacenamiento son valores distintos. | Módulo propietario |

Un módulo lee mediante contratos y muta con autorización del propietario. La aprobación puede invocar la creación de la tarea **dentro de la misma sesión SQLite**, sin invocar un consumidor externo. El portal legacy y el almacén de n8n conservan su propia persistencia. UiPath y n8n se autentican por contratos y carecen de acceso a tablas de DocuFlow.

## Esquema lógico ratificado

Convenciones SQLite y SQLAlchemy. `T` = TEXT, `I` = INTEGER, `J` = TEXT con JSON validado en aplicación. Los campos listados son **NOT NULL** salvo `?`. `id` indica PK UUID TEXT. Fechas `*_at` son UTC ISO 8601 normalizado, `*_date` son YYYY-MM-DD. Importes guardados en unidades menores se validan con CHECK de tipo entero y rango. Booleanos INTEGER con CHECK 0/1. Las FK usan RESTRICT en borrado y actualización salvo decisión posterior. Activar FK por conexión. Los catálogos y usuarios se desactivan y se conserva trazabilidad. `UQ` es UNIQUE, `IX` es índice no único. Los enums referencian [estados](state-machine.md) y [autorización](authorization-matrix.md).

| Tabla | Columnas y tipos | Integridad, cardinalidad e índices |
|---|---|---|
| users | id, login_normalized T, password_hash T, display_name T, email T?, role T, is_active I, version I, created_at T | UQ(login_normalized). CHECK rol humano válido, version≥1. Email autorizado en despacho. |
| procedure_types | code T PK, name T, active I, default_evaluator_id T? | CHECK code DF-01/DF-02. FK evaluador → users. El servicio valida rol y estado activo al asignar. |
| procedure_requirements | procedure_code T, doc_type T, required I | PK(procedure_code,doc_type), FK procedure_code → procedure_types. Catálogo 3+2. |
| expedients | id, code T, procedure_code T, owner_id T, assignee_id T?, state T, version I, current_revision_no I?, effective_input_seq I, created_at T, updated_at T | UQ(code), UQ(id,procedure_code). FK tipo y usuarios. FK(id,current_revision_no) → document_revisions(expedient_id,revision_no). CHECK estado permitido, versión≥1 y secuencia≥0. IX(owner_id,state,updated_at), IX(assignee_id,state,updated_at), IX(procedure_code,state). |
| documents | id, expedient_id T, procedure_code T, doc_type T, version_no I, storage_key T, original_name T, sha256 T, media_type T, size_bytes I, pages I?, uploaded_by T, uploaded_at T | FK(expedient_id,procedure_code) → expedients, FK(procedure_code,doc_type) → procedure_requirements, FK uploaded_by → users. UQ(expedient_id,doc_type,version_no), UQ(id,expedient_id,doc_type), UQ(storage_key). CHECK tipos admitidos, tamaño 1..10 000 000 bytes, PDF con pages no nulo entre 1 y 10, imágenes con pages NULL. IX(sha256). |
| document_revisions | id, expedient_id T, revision_no I, submitted_by T, submitted_at T | FK expediente y usuario. UQ(expedient_id,revision_no), UQ(id,expedient_id). CHECK revision≥1. |
| revision_documents | revision_id T, expedient_id T, doc_type T, document_id T | PK(revision_id,doc_type). FK(revision_id,expedient_id) → document_revisions, FK(document_id,expedient_id,doc_type) → documents. UQ(revision_id,document_id). Garantiza mismo expediente y slot. |
| processing_jobs | id, revision_id T, status T, active_attempt_id T?, published_attempt_id T?, available_at T, created_at T, version I | UQ(revision_id), UQ(id,revision_id). FK revisión. FK(id,active_attempt_id) y FK(id,published_attempt_id) → processing_attempts(job_id,id). CHECK estado válido. IX(status,available_at). |
| processing_attempts | id, job_id T, revision_id T, attempt_no I, started_at T, lease_until T, finished_at T?, result_code T? | FK(job_id,revision_id) → processing_jobs, UQ(job_id,attempt_no), UQ(job_id,id), UQ(id,revision_id). CHECK attempt_no≥1. IX(lease_until) parcial cuando finished_at IS NULL. |
| extraction_results | id, revision_id T, document_id T, attempt_id T, schema_version T, prompt_version T, model T, original_data J, commercial_key T?, created_at T | FK(revision_id,document_id) → revision_documents, FK(attempt_id,revision_id) → processing_attempts. UQ(attempt_id,document_id), UQ(id,revision_id). original_data conserva datos normalizados y evidencia original por campo si existe, vinculados al documento y al intento. IX(commercial_key) solo claves completas. Buscar duplicidad también en claves efectivas corregidas. |
| extraction_corrections | id, extraction_id T, revision_id T, input_seq I, field_pointer T, previous_value J, new_value J, reason T, actor_id T, created_at T | FK(extraction_id,revision_id), FK actor. UQ(revision_id,input_seq,field_pointer); varias correcciones de una solicitud comparten input_seq. Nunca sobrescribir filas previas. |
| validation_runs | id, revision_id T, input_seq I, evaluated_at T, rules_version T, requested_amount_minor I?, document_total_minor I?, paid_amount_minor I? | FK revisión. UQ(id,revision_id). IX(revision_id,input_seq,evaluated_at). Los importes finales calculados quedan vinculados a la revisión y secuencia exactas. CHECK tipo entero y límite técnico de ±99 999 999 999 999 céntimos para los no nulos, dentro del rango INTEGER de SQLite. |
| validation_results | run_id T, rule_id T, subject_key T, outcome T, severity T, evidence J | PK(run_id,rule_id,subject_key), FK corrida. CHECK enums del [motor](business-rules.md). subject_key distingue documento/partida y permite un valor de expediente para reglas globales. |
| reviews | id, revision_id T, expedient_id T, validation_run_id T, decision T, reason T?, reviewer_id T, decided_at T | UQ(revision_id), UQ(id,expedient_id,revision_id,decision). FK revisión y corrida compuestas, FK reviewer. CHECK APPROVE/OBSERVE/REJECT, razón no vacía en OBSERVE/REJECT. |
| automation_jobs | id, review_id T, expedient_id T, revision_id T, review_decision T, status T, active_attempt_id T?, external_code T?, payload_snapshot J, created_at T, version I | UQ(review_id), UQ(expedient_id), UQ(external_code) para códigos no nulos. Verificar unicidad y recuperación del código en el portal en IMP-021/023. FK(review_id,expedient_id,revision_id,review_decision) → reviews, CHECK review_decision=APPROVE. FK(id,active_attempt_id) → automation_attempts(job_id,id). CHECK SUCCEEDED implica external_code no vacío. IX(status,created_at). |
| automation_attempts | id, job_id T, attempt_no I, principal T, mode T, lease_until T, started_at T, finished_at T?, outcome T?, confirmation J? | FK tarea. UQ(job_id,attempt_no), UQ(job_id,id), CHECK mode REGISTER/RECONCILE. IX(lease_until) parcial para intentos abiertos. |
| workflow_events | id, expedient_id T, revision_id T?, event_type T, schema_version I, aggregate_version I, correlation_id T, payload J, occurred_at T | FK expediente y FK(revision_id,expedient_id) cuando aplica. UQ(expedient_id,aggregate_version,event_type). IX(expedient_id,aggregate_version,occurred_at). |
| notifications | id, event_id T, workflow T, recipient T?, status T, active_attempt_id T?, provider_idempotency_key T, provider_message_id T?, created_at T, resolved_at T?, version I | UQ(event_id), UQ(provider_idempotency_key), FK evento. FK(id,active_attempt_id) → notification_attempts(notification_id,id). CHECK workflow WF-01/02/03, estado del ciclo y recipient obligatorio salvo FAILED por contacto faltante. CHECK ACCEPTED exige provider_message_id no vacío. La aceptación no acredita entrega. IX(status,created_at). |
| notification_attempts | id, notification_id T, attempt_no I, started_at T, deadline_at T, finished_at T?, outcome T?, provider_message_id T?, reason_code T? | FK notificación. UQ(notification_id,attempt_no), UQ(notification_id,id). El intento usa la clave estable de su notificación. CHECK de resultado con provider_message_id no nulo y no vacío en ACCEPTED, y reason_code no nulo y no vacío en FAILED/UNCERTAIN sin ID de aceptación. IX(deadline_at) parcial para intentos abiertos. |
| outbox | event_id T PK, state T, available_at T, lease_until T?, dispatch_count I, last_error_code T? | FK event_id → notifications(event_id) para un destino autorizado por evento. CHECK READY/LEASED/DISPATCHED/HELD y dispatch_count≥0. Lease obligatorio en LEASED. IX(state,available_at). Se persiste en la transacción del emisor. |
| audit_logs | id, expedient_id T?, actor_user_id T?, service_principal T?, actor_kind T, action T, subject_id T?, outcome T, correlation_id T, details J, occurred_at T | FK expediente/usuario cuando existen. CHECK actor humano con usuario, técnico o interno con principal. IX(expedient_id,occurred_at), IX(correlation_id). Inmutable y sin secretos. |
| idempotency_requests | principal_key T, operation_key T, idempotency_key T, request_hash T, status_code I, resource_id T?, result J?, expires_at T | PK(principal_key,operation_key,idempotency_key), IX(expires_at). Guardar referencia o respuesta mínima sin tokens ni URL de almacenamiento. operation_key incorpora clase de operación y recurso objetivo canónico. Huella incluye precondiciones aplicables y cuerpo normalizado. Si el cuerpo contiene credenciales usar una huella autenticada con clave privada del servidor. La vigencia de 24 h limita el replay REST. Las restricciones de negocio perduran. Comprobar identidad activa y alcance vigente antes de resolver el replay. Una huella idéntica dentro de la ventana devuelve la respuesta confirmada sin ejecutar de nuevo el CAS. Con una clave nueva se aplica la versión actual. |

Eliminar credenciales y referencias sensibles de payloads de auditoría, eventos y errores. Un evento visible al solicitante filtra datos y motivos internos según autorización. Datos de terceros en índices de duplicidad se limitan a revisión autorizada. Normalización y alcance de búsqueda corresponden a [D06](../architecture/adr/d06-reglas-monetarias-y-documentales.md).

## Frontera transaccional y recuperación

- Versionado optimista con versión de expediente y secuencia de datos efectivos. Una evaluación determina los hallazgos de la revisión y secuencia exactas. Un cambio de corrección o un nuevo resultado efectivo avanza la secuencia. Una decisión comprueba versión, revisión y secuencia frente a su corrida. Si la corrida aún no existe para la secuencia, se revalida antes de aceptar la decisión. La vigencia de cotización se calcula al decidir.
- Al aprobar, el UPDATE condicional cambia el expediente y la transacción inserta revisión de decisión, transiciones ordenadas, auditoría, eventos y la tarea. Usar versiones consecutivas para las dos transiciones de aprobación. Si falla cualquier inserción, revertir todo. UQ de la revisión y de la tarea cierra la carrera incluso si dos clientes envían claves distintas. La restricción de tarea única por expediente aplica al flujo actual, que carece de reapertura posaprobación.
- Adquirir trabajos y publicar resultados con compare-and-set sobre revisión, intento y versión. Expirar lease con reloj servidor, persistir el resultado incierto cuando hubo posible efecto externo y conciliar antes de repetir. Las operaciones de red quedan fuera de la transacción.
- El volumen de blobs no participa en la transacción SQLite. Escribir y validar en una ubicación temporal, promover sin sobrescribir y luego confirmar metadatos. Un fallo entre promoción y commit deja un blob huérfano, que se detecta por reconciliación al reiniciar. Un original ya referenciado jamás es candidato a limpieza. Las copias de seguridad deben abarcar metadatos y archivos con una estrategia consistente.
- SQLite tiene afinidad dinámica. Usar CHECK `typeof(col)='integer'` junto al rango para columnas monetarias. En CHECK condicionales sobre valores anulables exigir `IS NOT NULL` antes del rango o longitud. Esto aplica a `pages` para PDF, `external_code` cuando RPA tiene estado SUCCEEDED y `provider_message_id` cuando notificaciones tiene estado ACCEPTED. Usar CHECK de dominios y JSON validado por aplicación. Los FKs compuestos tienen sus UQ padre declarados. El orden de alta debe permitir insertar primero la fila padre con puntero NULL y actualizarlo tras crear el intento o revisión dentro de la misma transacción.

## Dinero exacto y cálculo D06

- **Importe final.** Recibir y devolver cadenas decimales, cuantizar a dos decimales con ROUND_HALF_UP y almacenar céntimos PEN en INTEGER firmado. Nunca convertir a float ni confiar en afinidad DECIMAL/NUMERIC. Usar Decimal al calcular y comparar enteros de céntimos para totales finales. SQLite conserva valores INTEGER firmados de 64 bits. [Afinidades SQLite](https://www.sqlite.org/datatype3.html)
- **Precisión intermedia.** Cadenas canónicas con hasta 12 dígitos enteros y 6 fraccionarios para cantidad y precio unitario reportado. Totales declarados admiten hasta 12 enteros y 2 decimales. Aritmética Decimal con precisión de al menos 50 para productos, ajustes expresamente documentados y suma de hasta 1000 partidas como límite técnico. Si la fuente excede capacidad, señalar pendiente para revisión y conservar evidencia. Persistir cantidad y precio unitario originales como TEXT dentro del JSON. Materializar los céntimos finales validados como INTEGER en la corrida, que sirve de base para la decisión y las proyecciones. Con los máximos de A06, cada multiplicación de dos valores de 18 dígitos significativos requiere hasta 36 dígitos y sumar 1000 partidas puede añadir hasta 3. La precisión mínima de 50 cubre esos productos y esa agregación antes de la cuantización. Antes de convertir a entero para SQLite, verificar en Decimal los céntimos de cada subtotal, total y acumulación que se vaya a persistir, incluidos los intermedios materializados. Aplicar ROUND_HALF_UP en el punto de cierre monetario y comprobar el rango firmado inclusivo [-9223372036854775808, 9223372036854775807] y el límite técnico de la columna. Para agregaciones persistidas, usar suma exacta y guardar solo resultados comprobados, sin depender de SUM de SQLite. Rechazar con MONETARY_OVERFLOW fuera del rango firmado, HTTP 422 cuando provenga de una solicitud REST. Si únicamente se supera un límite técnico de entrada dentro del rango INTEGER, devolver el error de validación aplicable. En procesamiento interno registrar el fallo controlado, conservar la evidencia y revertir cualquier escritura parcial. No usar float ni truncar.
- **Ejemplo sintético.** 3.125 × 2.345678 = 7.33024375. Redondeo final de la partida da S/ 7.33 y almacenamiento 733. Con descuento explícito de S/ 0.13 aplicado a esa base, el neto exacto es 7.20024375 antes del redondeo final. Aplicar impuestos solo con datos explícitos y sin doble contarlos cuando el precio ya es final. Una base de impuestos ambigua queda pendiente. El cálculo técnico obtiene las partidas sin redondear su precio unitario antes de multiplicar. La reconciliación entre suma de partidas redondeadas y total del documento se decide conforme a la evidencia de redondeo que conste y se registra. Cuando no esté clara, requiere revisión. C04 compara totales finales estrictamente y las tolerancias RN-R02/R03/C06 admiten diferencia absoluta ≤ 1 céntimo, nunca en positividad ni tope.
- Cuando importe final no se pueda verificar por información faltante o se indique otra moneda, conservar el dato observado y registrar la condición pendiente o no conforme de la validación aplicable. Aplicar el efecto de RN-011 a requisitos obligatorios. El MVP opera en PEN y carece de conversión de moneda.

## Relaciones

```mermaid
erDiagram
  USERS ||--o{ EXPEDIENTS : posee
  USERS o|--o{ EXPEDIENTS : evalua
  USERS o|--o{ PROCEDURE_TYPES : configura
  PROCEDURE_TYPES ||--o{ PROCEDURE_REQUIREMENTS : define
  PROCEDURE_TYPES ||--o{ EXPEDIENTS : tipifica
  PROCEDURE_REQUIREMENTS ||--o{ DOCUMENTS : admite
  EXPEDIENTS ||--o{ DOCUMENTS : conserva
  EXPEDIENTS ||--o{ DOCUMENT_REVISIONS : presenta
  DOCUMENT_REVISIONS ||--o{ REVISION_DOCUMENTS : fija
  DOCUMENTS ||--o{ REVISION_DOCUMENTS : referencia
  DOCUMENT_REVISIONS ||--|| PROCESSING_JOBS : origina
  PROCESSING_JOBS ||--o{ PROCESSING_ATTEMPTS : ejecuta
  PROCESSING_ATTEMPTS ||--o{ EXTRACTION_RESULTS : devuelve
  REVISION_DOCUMENTS ||--o{ EXTRACTION_RESULTS : sustenta
  EXTRACTION_RESULTS ||--o{ EXTRACTION_CORRECTIONS : recibe
  DOCUMENT_REVISIONS ||--o{ VALIDATION_RUNS : evalua
  VALIDATION_RUNS ||--o{ VALIDATION_RESULTS : contiene
  VALIDATION_RUNS ||--o| REVIEWS : sustenta
  DOCUMENT_REVISIONS ||--o| REVIEWS : resuelve
  REVIEWS ||--o| AUTOMATION_JOBS : aprueba
  AUTOMATION_JOBS ||--o{ AUTOMATION_ATTEMPTS : ejecuta
  EXPEDIENTS ||--o{ WORKFLOW_EVENTS : emite
  WORKFLOW_EVENTS ||--o| NOTIFICATIONS : solicita
  NOTIFICATIONS ||--|| OUTBOX : despacha
  NOTIFICATIONS ||--o{ NOTIFICATION_ATTEMPTS : intenta
  EXPEDIENTS o|--o{ AUDIT_LOGS : registra
  IDEMPOTENCY_REQUESTS {
    TEXT principal_key PK
    TEXT operation_key PK
    TEXT idempotency_key PK
  }
```

La tabla de idempotencia no tiene FK polimórfica. La huella propuesta incluye operación, recurso objetivo, campos relevantes, versión esperada y hash de archivo si aplica. La pertenencia del recurso se verifica con el permiso vigente antes de devolver un replay. Un replay exacto autorizado se comprueba antes de rechazar la versión antigua que produjo su propio efecto. La misma clave para una huella distinta devuelve 409. Un fallo previo al commit deja la operación disponible para un nuevo intento. Tipos exactos y restricciones se verificarán en migraciones y pruebas posteriores, fuera de este diseño.
