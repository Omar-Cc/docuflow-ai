# Integración RPA atendida

**Contrato 1.0.0 · Ratificado en IMP-002.3.** [Word §§7.1, 14.1 y 15](../source/Info%20del%20proyecto.docx) · [D02](../architecture/adr/d02-versionamiento-y-atomicidad.md) · [D05](../architecture/adr/d05-idempotencia-rpa.md) · [OpenAPI](openapi.yaml)

## Frontera y tarea

IMP-019 crea la tarea PENDING en la transacción de aprobación con sus eventos y dos transiciones auditadas. El snapshot incorpora jobId, reviewId, revisionId, expedientCode, procedureCode, approvedAt y approvedAmountMinor en PEN cuando el formulario lo exige. Solo se entregan campos justificados por el formulario del portal. La estructura mínima debe estar migrada antes o durante IMP-019. IMP-022 reclama, aplica resultados y reencola la misma tarea. IMP-023 ejecuta el robot UiPath atendido en Studio/Robot por la interfaz del portal, después del commit. El portal impone unicidad por expedientCode.

| Operación original | Principales datos | Semántica y errores |
|---|---|---|
| POST /api/v1/rpa/jobs/claim | Identidad técnica UiPath, Idempotency-Key. Respuesta RpaClaim con jobId, attemptId, leaseUntil, mode y snapshot. | CAS sobre PENDING y elegibilidad. Si no hay tarea, 204. Una clave repetida solo devuelve el mismo intento mientras resulte vigente. No reservar trabajo mientras el operador esté ausente. |
| POST /api/v1/rpa/jobs/{id}/result | Identidad UiPath, attemptId, outcome y confirmación cuando REGISTERED. | 200 si aplica o reproduce un resultado idéntico todavía aplicable del mismo intento. 409 si obsoleto, expirado o resultado contradictorio. 422 estructura/evidencia inválida. 404 recurso no accesible. |
| POST /api/v1/rpa/jobs/{id}/retry | Administrador, Idempotency-Key e If-Match de tarea. Motivo de reintento. | Solo FAILED o UNCERTAIN. 202 con estado PENDING de la misma tarea. 409 si está reclamada, registrada u otra precondición incompatible. 412 si versión obsoleta y 428 si falta If-Match. |

La única identidad técnica de este contrato está restringida al ámbito UiPath y se valida antes de leer tarea. El controlador valida que el lease y principal corresponden al intento. Todo intento y adjudicación se auditan con correlación, fecha y resultado. Un replay exacto no produce movimiento nuevo y una misma clave con cuerpo diferente es 409.

## Resultado, confirmación y conciliación

- REGISTERED exige **confirmación observable en la interfaz del portal**. Confirmación v1 lleva portalExpedientCode, externalCode y confirmedAt. La confirmación se puede obtener tras insertar o al buscar un registro existente por código. Adjuntar evidenceRef sanitizada cuando exista evidencia custodiada. Un texto libre de “éxito” carece de valor de confirmación. El backend valida identidad, correlación, código exacto y vigencia. El portal simulado sigue siendo el destino real del robot de la demostración.
- FAILED implica fallo conocido y certeza suficiente de que no hubo confirmación ni escritura incierta. Incluir reasonCode. Si pudo haberse guardado el registro o no se alcanzó el portal para verificar, usar UNCERTAIN. Expirar un lease con posible efecto entra en ERROR_RPA/UNCERTAIN. Cualquier aprobación permanece en historial.
- La tarea reencolada tras UNCERTAIN se reclama en modo RECONCILE. Buscar por código antes de cualquier nuevo registro. Si aparece confirmación, devolver REGISTERED con el código original. Si la consulta confirma ausencia de manera concluyente, se admite completar el registro en el intento vigente bajo la restricción de unicidad del portal. Si no se puede determinar, devolver UNCERTAIN sin escribir. El robot vuelve a comprobar vigencia local antes de enviar el formulario y el portador del contrato no puede extender el lease en v1.
- Si vence el lease, se rechaza el callback del intento obsoleto aunque informe éxito. Registrar el hecho sanitizado para conciliación y recuperar el código mediante el portal en un intento vigente. Resolver carreras externas mediante la unicidad del portal y revisión posterior. Reintentar sin duplicar la fila de tarea.

### Parámetros iniciales de RPA

Timeout de hasta 30 s por navegación/acción, presupuesto operativo agregado de 120 s y lease de 180 s desde el claim. Cada acción se acota también por el presupuesto restante. Reservar los 60 s restantes para reportar evidencia o clasificar incertidumbre. El control usa reloj del servidor. Timeout HTTP de resultado de 10 s y hasta un reenvío idéntico si el lease sigue vigente y queda margen para completarlo. Esta repetición solo reporta el mismo resultado, nunca vuelve a escribir en el portal. Tras expirar, el operador debe conciliar con intento nuevo autorizado. Son valores iniciales a probar en el equipo de integración. El preflight debe confirmar Studio Desktop, Robot, Assistant cuando aplique, extensión del navegador, licencia, sesión atendida y accesibilidad de la interfaz. La disponibilidad declarada de Studio Desktop por sí sola no acredita ejecución.

[Estados](../domain/state-machine.md) · [Configuración](environment-contract.md)
