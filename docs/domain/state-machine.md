# Máquina de estados del expediente y procesos

**Contrato 1.0.0 · Ratificado en IMP-002.3.** Etiquetas de [Word §7.1, figura 2](../source/Info%20del%20proyecto.docx). A04 y A07 fijan versiones, condiciones de concurrencia y valores operativos iniciales. [D01–D11](../architecture/adr/README.md) · [Datos](data-model.md) · [RBAC](authorization-matrix.md)

| Código público | Etiqueta |
|---|---|
| BORRADOR | Borrador |
| PRESENTADO | Presentado |
| EN_PROCESAMIENTO_IA | En procesamiento IA |
| EN_EVALUACION | En evaluación |
| OBSERVADO | Observado |
| APROBADO | Aprobado |
| RECHAZADO | Rechazado |
| PENDIENTE_REGISTRO | Pendiente de registro |
| REGISTRO_EN_PROCESO | Registro en proceso |
| ERROR_RPA | Error RPA |
| REGISTRADO | Registrado |

## Transiciones públicas

Toda transición válida registra actor, fecha UTC, origen, destino, revisión y correlación en historial y auditoría. Los eventos nombrados se persisten en la transacción local. Para errores de autenticación, autorización o precondición se rechaza la operación sin transición ni evento de dominio y se audita según el tipo de fallo. En cada fila aplican CAS sobre estado y versión, control de recurso y la [semántica HTTP](../contracts/openapi.yaml).

| Origen → destino | Acción y actor | Precondiciones y validación | Efectos y eventos | Error e idempotencia |
|---|---|---|---|---|
| ∅ → BORRADOR | Crear, solicitante activo | Tipo del catálogo vigente, identidad del token. Elegir evaluador activo configurado o asignación nula. | Generar código, versión 1 y asignación. `ExpedientCreated`. | Repetición con misma clave y solicitud devuelve el recurso. Diferencia de cuerpo para una misma clave, 409. |
| BORRADOR → PRESENTADO | Presentar, solicitante propietario | Versión esperada. Documentos elegidos válidos si existen. Faltantes permitidos. | Instantánea de revisión y trabajo IA QUEUED en una transacción. `ExpedientSubmitted`. | Reintento exacto devuelve misma revisión, 412 si versión distinta, 409 si estado incompatible. |
| OBSERVADO → PRESENTADO | Subsanar y presentar, propietario | Versión esperada y estado observado. Fijar las últimas versiones de slots aplicables, incluidos los originales conservados. | Siguiente revisión y trabajo IA QUEUED en una transacción. `ExpedientSubmitted` con origen OBSERVADO. | La revisión previa se conserva. Una repetición exacta no crea otra revisión. |
| PRESENTADO → EN_PROCESAMIENTO_IA | Tomar tarea, ejecutor interno | Revisión vigente, trabajo reclamable. `process` por administrador puede solicitar ejecución sin duplicar el arranque. | Reservar intento y lease. `IaProcessingStarted`. | Doble claim produce un solo ganador. Fallo de ejecución queda en el ciclo IA. |
| EN_PROCESAMIENTO_IA → EN_EVALUACION | Publicar resultados, ejecutor interno | Intento vigente sin expirar, revisión vigente y salida válida. Faltantes documentales se materializan en hallazgos. | Publicar extracciones, fijar secuencia efectiva, corrida inicial de validación y éxito del trabajo. `IaProcessingCompleted`. | Error del proveedor o salida inválida conserva el estado público y registra fallo de tarea. Un resultado obsoleto queda descartado. |
| EN_EVALUACION → OBSERVADO | Decidir, evaluador/admin autorizado por recurso | Versión, revisión y secuencia vigentes. Razón humana obligatoria. | Guardar decisión, historial y notificación WF-01 con outbox. `ReviewDecided`. | Misma clave devuelve el mismo resultado. Nueva decisión para la misma revisión, 409. |
| EN_EVALUACION → RECHAZADO | Decidir, evaluador/admin autorizado por recurso | Versión, revisión y secuencia vigentes. Razón humana obligatoria. | Guardar decisión, historial y notificación WF-02 con outbox. `ReviewDecided`. | Rechazo terminal. Fallo al persistir revierte la transición completa. |
| EN_EVALUACION → APROBADO | Decidir, evaluador/admin autorizado por recurso | Versión, revisión y secuencia vigentes. Validaciones obligatorias conformes, vigencia calculada al decidir y revisión humana de alertas registrada. | Guardar aprobación e historial. `ReviewDecided` con APPROVE. Misma transacción que la fila siguiente. | Solo una decisión vigente. Fallo al crear tarea revierte también aprobación y eventos. |
| APROBADO → PENDIENTE_REGISTRO | Persistir tarea, caso de uso de aprobación de IMP-019 | Aprobación en la misma transacción y tarea única por revisión. | Insertar tarea RPA PENDING y su snapshot mínimo. `RpaTaskQueued`. APROBADO se conserva en historial incluso si el estado devuelto tras commit es PENDIENTE_REGISTRO. | UQ más CAS. IMP-022 carece de responsabilidad de creación. |
| PENDIENTE_REGISTRO → REGISTRO_EN_PROCESO | Claim, identidad UiPath | Tarea persistida por IMP-019 y elegible. Intento nuevo, tipo REGISTER o RECONCILE según evidencia. | Reservar lease y tentativa. `RpaClaimed`. | Claim atómico. Sin tarea elegible devuelve 204. Una clave repetida solo reproduce un claim aún vigente del mismo principal. |
| REGISTRO_EN_PROCESO → REGISTRADO | Resultado, UiPath | Intento vigente, evidencia positiva del portal, código de expediente correspondiente y código externo. | Confirmar intento y tarea, guardar código, generar `RpaRegistered`, notificación WF-03 y outbox. | Mismo resultado idéntico reproduce. Un resultado de otro intento devuelve 409. Nunca registrar sin evidencia. |
| REGISTRO_EN_PROCESO → ERROR_RPA | Resultado fallido/incierto, UiPath, o expiración, ejecutor | Intento vigente o vencido comprobado. Distinguir fallo cierto previo a efecto e incertidumbre de efecto. | Conservar aprobación y guardar fallo o incertidumbre. `RpaFailed` o `RpaUncertain`. | El resultado tardío se rechaza. Repetición del mismo resultado ya aplicado es replay sin transición adicional. |
| ERROR_RPA → PENDIENTE_REGISTRO | Reintentar, administrador autorizado | Tarea fallida o incierta sin lease vigente. Para incertidumbre se exige modo conciliación antes de cualquier repetición. | Reencolar la misma tarea. `RpaRetryRequested`. | Clave repetida reproduce. Carrera con otro reintento se resuelve por versión y estado. |

Acciones sin cambio público. Subir o sustituir documento en BORRADOR/OBSERVADO con nueva versión. La reasignación E08 verifica elegibilidad y versión y registra actor y motivo. El borrador se recupera con su tipo persistido y la última versión por slot vía E02. E01 queda diferida. Corregir en EN_EVALUACION incrementa versión y secuencia efectiva y obliga a revalidar. Reintentar IA conserva EN_PROCESAMIENTO_IA. El correo modifica exclusivamente su propio ciclo. REGISTRADO no tiene transición de salida en el MVP.

## Ciclos internos

| Proceso | Estados y transiciones | Control y recuperación |
|---|---|---|
| IA | QUEUED → RUNNING → SUCCEEDED o FAILED. RUNNING → QUEUED tras fallo transitorio con cupo y espera. FAILED → QUEUED por administrador. | Un trabajo por revisión, intento nuevo en cada claim. Resultado de intento vencido, no vigente o de revisión reemplazada se descarta. Tras agotar cupo o fallo no transitorio, mostrar fallo recuperable sin cambiar estado público. El reintento manual no borra intentos ni reinicia silenciosamente el historial. |
| RPA | PENDING → RUNNING → SUCCEEDED, FAILED o UNCERTAIN. FAILED/UNCERTAIN → PENDING por administrador. | Lease por intento. Al vencer, registrar UNCERTAIN si pudo haber escritura. RECONCILE consulta el portal antes de repetir. La decisión de aprobación se conserva. Aceptar actualizaciones solo del intento vigente y rechazar resultados obsoletos. |
| Notificación | PENDING → DISPATCHING → ACCEPTED, FAILED o UNCERTAIN. FAILED → PENDING cuando se comprueba que no se aceptó y aplica política. UNCERTAIN → ACCEPTED o FAILED solo por evidencia correlacionada. Contacto ausente se registra en FAILED desde creación. | Outbox separado usa READY → LEASED → DISPATCHED o HELD. Un fallo conocido sin efecto puede volver a READY. HELD exige decisión con evidencia. ACCEPTED significa aceptación de Resend con un ID externo. Cualquier evidencia de entrega se evalúa aparte. Un callback tardío solo resuelve incertidumbre si corresponde al intento pendiente y aún no se reemplazó. |

### Parámetros iniciales de IA

Timeout máximo de 45 s por llamada, máximo acumulado de 120 s por intento y lease de 150 s. Cada llamada recibe el menor entre 45 s y el presupuesto restante. Al agotar 120 s se termina el intento de forma controlada, sin iniciar llamadas adicionales. Los 30 s de margen permiten cerrar y publicar localmente mediante CAS mientras el lease siga vigente. Hasta dos reintentos automáticos por ciclo, cada uno con intento nuevo y espera de 5 o 20 s, respectivamente, fuera del intento anterior y jitter acotado del 20 %. Señales transitorias son timeout, transporte, 429 y 5xx recuperables. Error de credencial, esquema persistente o entrada inválida queda FAILED. En 429 respetar la espera del proveedor si se puede programar un nuevo intento autorizado sin superar el cupo. Una espera mayor que el presupuesto operativo deja el trabajo recuperable en lugar de mantener una llamada o lease abierto. Una ejecución vencida se recupera con nuevo intento según el presupuesto. Ajustar con cuota y rendimiento observados, conforme a [D01](../architecture/adr/d01-procesamiento-ia.md) y [D09](../architecture/adr/d09-gemini-y-extraccion.md). Los tiempos son límites técnicos, independientes de la mediana objetivo D11.

[Eventos](../contracts/integration-events.md) · [RPA](../contracts/rpa-contract.md) · [Notificaciones](../contracts/notification-contract.md)
