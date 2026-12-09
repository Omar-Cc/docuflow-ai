# Autenticación y autorización

**Contrato 1.0.0 · Ratificado en IMP-002.3.** [Word §§6 y 15](../source/Info%20del%20proyecto.docx) · [D03](../architecture/adr/d03-autenticacion-jwt.md) · [D04](../architecture/adr/d04-asignacion-evaluadores.md) · [D05](../architecture/adr/d05-idempotencia-rpa.md) · [OpenAPI](../contracts/openapi.yaml)

## Modelo de control

Identidad humana JWT Bearer de 15 min vigente, token en memoria y sin refresh. Verificar firma, emisor/audiencia cuando se configuren, expiración y usuario activo y permisos actuales en cada solicitud. Derivar rol del estado vigente, sin confiar en el payload del cliente para propietario, rol o asignación. Logout cliente elimina sesión y caché. Vigencia residual conforme D03. Las identidades técnicas usan credenciales independientes, ligadas a interfaz y propósito. UiPath y n8n no tienen roles humanos.

Alcance de A03 conforme a la matriz Word. “Asignado” significa que el recurso está asignado al actor. Un administrador dispone de vista operativa limitada para detectar expedientes sin asignar y para asignar o reasignar. Consultar o decidir el expediente completo continúa bajo el alcance propio o asignado que corresponda a su rol. Un administrador activo es elegible para asignación y puede evaluar si está asignado. El evaluador recibe solo agregados de sus asignados. El acceso técnico a callbacks limita además a recursos e intentos emitidos para ese principal. Denegación por defecto.

| Acción / operaciones | Solicitante | Evaluador | Administrador | UiPath | n8n |
|---|---|---|---|---|---|
| Login y /auth/me | Sí | Sí | Sí | — | — |
| Catálogo de trámites | Sí | Sí | Sí | — | — |
| Listar y ver expediente | Propio | Asignado | Propio/asignado. Vista operativa mínima para gestionar asignación, separada del detalle. | — | — |
| Crear expediente | Sí, propiedad autenticada | — | — | — | — |
| Recuperar y completar borrador RF-005 | Propio. Detalle, E02, contenido y carga de nuevas versiones por slot. | — | — | — | — |
| Adjuntar, sustituir, presentar y subsanar | Propio en BORRADOR/OBSERVADO | — | — | — | — |
| Ver metadatos, versión y contenido | Propio, versiones autorizadas de su expediente | Asignado, revisión presentada o histórica | Propio/asignado, revisión autorizada. Gestión no habilita acceso al contenido | — | — |
| Consultar validaciones e historial | Propio, vista externa filtrada | Asignado | Propio/asignado, auditoría general por vía administrativa | — | — |
| Progreso IA, ampliación E03 | Estado propio, sin detalles internos | Asignado | Propio/asignado. Diagnóstico operativo según permiso | — | — |
| Solicitar arranque o reintento IA, /process | — | — | Administrador autorizado sobre el expediente y acción | — | — |
| Revisar extracción, ampliación E04 y PATCH original | — | Asignado, corrección solo EN_EVALUACION | Evaluación autorizada bajo alcance asignado, corrección solo EN_EVALUACION | — | — |
| Aprobar, observar o rechazar | — | Asignado, EN_EVALUACION | Evaluación autorizada bajo alcance asignado, EN_EVALUACION | — | — |
| Asignar y reasignar, E08 | — | — | Sí, según elegibilidad y auditoría. Estado vigente y versión requeridos | — | — |
| Gestión de usuarios, E07 | — | — | Alta, consulta y actualización autorizadas. Verificar capacidad vigente y auditar. DTO sin hashes, contraseñas ni tokens. | — | — |
| Claim y resultado RPA | — | — | — | Sí, tarea e intento propios | — |
| Reintento RPA y tablero E06 | — | — | Operación administrativa autorizada sobre tarea | — | — |
| Despacho workflow n8n | — | — | — | — | Receptor verifica identidad del backend en n8n. n8n usa una credencial distinta hacia Resend. |
| Resultado de envío por Resend en operación original | — | — | — | — | Sí, notificación asignada a su workflow e intento y credencial de callback backend. |
| Historial de notificaciones E05 | Propio, estado visible | Asignado, vista filtrada | Propio/asignado, con proyección filtrada | — | — |
| Dashboard | — | Agregado de asignados | Global | — | — |
| Auditoría general E09 | — | — | Sí | — | — |
| Health / metrics | Health mínimo por red permitida. Metrics se reserva a la red de monitoreo, sin roles humanos en la API. | Igual | Igual | Sin privilegio a métricas | Sin privilegio a métricas |

E02–E09 están ratificadas. E01 queda diferida. La operación GET /metrics usa aislamiento por red y nunca publica etiquetas con datos personales o de expediente. GET /health no revela detalles del entorno. Un evaluador desasignado pierde acceso al detalle desde la siguiente solicitud, con independencia del registro histórico de su actor. UiPath obtiene un snapshot mínimo por claim. n8n recibe solo datos indispensables de la notificación.

## Casos negativos y política de información

| Caso | Respuesta y efecto |
|---|---|
| JWT ausente, expirado, inválido o usuario inactivo | 401. Sin acceso a recurso. Login inválido usa mensaje uniforme. |
| Rol humano válido que carece de capacidad, o principal de tipo incorrecto | 403. Probar solicitante que intenta `review`, evaluador que llama a `retry`, UiPath en callback de notificación y credencial de Resend usada como callback. |
| Recurso inexistente o ajeno a un rol que sí tiene capacidad | 404 uniforme. Probar ID y código adivinados, versión documental de expediente ajeno y evaluador desasignado. |
| Credencial de integración inválida | 401 y auditoría sanitizada. Credencial válida del otro servicio, 403. |
| Callback autorizado con intento vencido, incorrecto o resultado incompatible | 409 y auditoría sin cambiar estados. Replay exacto del resultado aplicado conserva la respuesta si pertenece al principal autorizado y todavía es el resultado del intento aplicable. |
| Mismo recurso, versión antigua | 412, o 428 si falta la precondición exigida. El cliente recarga el recurso autorizado. |
| Petición con campos para asignarse propietario, rol o estado arbitrario | Rechazar 422 por campo no admisible o 403 si operación no permitida. |
| Error externo en proceso autorizado | Queda registrado en su ciclo propio. La autorización nunca se amplía para resolver un fallo. |

El inventario REST incluye las 21 operaciones originales y las 10 adicionales ratificadas. La vista mínima administrativa de expedientes sin asignar usa assignmentState=UNASSIGNED del listado original. E08 escribe solo la asignación con If-Match, motivo y validación transaccional de elegibilidad. La desactivación o pérdida de rol inhabilita el acceso desde la siguiente solicitud. [Inventario y trazabilidad](../handoffs/IMP-002.md).
