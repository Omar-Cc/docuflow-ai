# IMP-001 — Baseline consolidado del MVP 1.0

La [especificación Word](../source/Info%20del%20proyecto.docx) y los [ADR canónicos aprobados](../architecture/adr/README.md) definen el alcance interno. Este documento resume su aplicación. El [roadmap preservado](../roadmap/master-development-roadmap.md) conserva la propuesta original. El [anexo de ajustes](../architecture/imp-001-ajustes-roadmap.md) registra sus diferencias frente a las decisiones expresas.

[D16](../architecture/adr/d16-resend-email-api.md) es una modificación aprobada después del cierre interno de IMP-001. Cambia el transporte de notificaciones. Los contratos reconciliados siguen en revisión de IMP-002.

## Alcance interno

- Demostración académica, local, no comercial y de una organización. Repositorio privado. Archivo del proyecto después de la presentación y evaluación. Monolito modular, persistencia SQLite y documental en volúmenes, y ejecución local mediante Docker Compose.
- **DF-01 Reembolsos** usa solicitud DOC-R01, comprobante DOC-R02 y evidencia de pago DOC-R03. **DF-02 Adquisiciones** usa solicitud DOC-C01 con partidas y cotización DOC-C02. Aplican las reglas monetarias y documentales de [D06](../architecture/adr/d06-reglas-monetarias-y-documentales.md).
- **P0 y P1** son exigibles para declarar completo el MVP. Son obligatorios MOD-01–12 y RF-001–033, incluidos dashboard, filtros y búsqueda, observabilidad y administración de usuarios y asignaciones. Seguridad, autorización, integridad, persistencia y reglas de negocio son exigibles. Admitir PDF, JPG y PNG sujetos a validación, hasta 10 MB por archivo y 10 páginas por PDF. [D12](../architecture/adr/d12-alcance-obligatorio.md)
- **Roles y autorización.** Solicitante, evaluador y administrador conforme a la matriz del Word. Aplicar autorización por recurso, verificación de usuario activo y permisos vigentes, y asignación por tipo de trámite. La ausencia de un evaluador activo se gestiona sin añadir un estado público. [D03](../architecture/adr/d03-autenticacion-jwt.md) · [D04](../architecture/adr/d04-asignacion-evaluadores.md)
- **Ingreso, IA y revisión.** Se puede presentar con faltantes para detectarlos. Los requisitos obligatorios incumplidos impiden aprobar. Se conservan originales, correcciones y revisiones. Gemini clasifica y extrae, el motor determinista valida y una persona aprueba, observa o rechaza. La subsanación preserva el historial. [D01](../architecture/adr/d01-procesamiento-ia.md) · [D02](../architecture/adr/d02-versionamiento-y-atomicidad.md) · [D09](../architecture/adr/d09-gemini-y-extraccion.md)
- **Automatización.** Una aprobación genera una única tarea RPA en su transacción. UiPath atendido en Windows registra en la interfaz de un portal simulado independiente. El resultado exige confirmación real del portal. n8n ejecuta las notificaciones de observación, rechazo y registro confirmado exclusivamente mediante Resend Email API. Los fallos de RPA conservan la aprobación y los fallos de correo conservan el estado administrativo. [D02](../architecture/adr/d02-versionamiento-y-atomicidad.md) · [D05](../architecture/adr/d05-idempotencia-rpa.md) · [D07](../architecture/adr/d07-notificaciones-outbox.md) · [D16](../architecture/adr/d16-resend-email-api.md)
- **API y operación.** Preservar los 21 pares método y ruta del Word §15, incluidos GET /health y GET /metrics. Aplican auditoría, dashboard, Prometheus/Grafana, GitHub Actions y GHCR conforme al Word y a los controles del proyecto. Las ampliaciones de API se autorizan por separado. [D13](../architecture/adr/d13-operaciones-api.md)
- **Stack.** El [catálogo autorizado de D15](../architecture/adr/d15-stack-tecnologico.md#decisión) es la referencia para cada capa. Incluye TanStack Router, versiones sujetas a verificación y cAdvisor opcional. [D08](../architecture/adr/d08-persistencia-sqlite.md) fija un proceso Uvicorn y diario tradicional inicial. [D10](../architecture/adr/d10-licencia-pymupdf.md) autoriza PyMuPDF bajo GNU AGPL v3 y mantiene pendiente la comprobación de cumplimiento.
- **Evaluación.** Las ocho metas del [ADR D11](../architecture/adr/d11-evaluacion-experimental.md) se miden con un protocolo previo y una muestra inicial ficticia de 10 reembolsos y 10 adquisiciones. Se propone conservar el umbral de correo de D11 y medir aceptación por Resend. La equivalencia del indicador requiere aprobación expresa. Una desviación requiere evidencia, justificación y aceptación expresa según los gates. El criterio de MVP completo es interno y queda separado de la evaluación académica externa.

### Estados públicos preservados

Borrador, Presentado, En procesamiento IA, En evaluación, Observado, Aprobado, Rechazado, Pendiente de registro, Registro en proceso, Error RPA y Registrado. Se conserva la figura 2 del Word. El fallo de IA pertenece a la tarea y las notificaciones tienen un ciclo independiente. [D01](../architecture/adr/d01-procesamiento-ia.md) · [D02](../architecture/adr/d02-versionamiento-y-atomicidad.md) · [D07](../architecture/adr/d07-notificaciones-outbox.md)

### Exclusiones y postergaciones

- P2 postergado. Incluye MOD-13/14, RF-034/035, exportaciones PDF/Excel, chatbot DocuAgent y Function Calling conversacional. El configurador dinámico de workflows también se posterga según el Word §3.2.
- Fuera del MVP por el Word §3.2. Firma digital certificada, SUNAT, ERP reales, UiPath Orchestrator, aplicación móvil, multiempresa, pasarelas de pago, despliegue en la nube, RAG y bases vectoriales.
- Restricciones ratificadas por ADR. Sin registro público, balanceo automático de asignaciones, refresh token, conversiones monetarias, requisitos tributarios externos, bloqueo automático por duplicidad, Redis, Celery, RabbitMQ u otros servicios de mensajería. Las ampliaciones de API y las sustituciones tecnológicas requieren aprobación.
- Las capacidades reales previstas son Gemini, UiPath atendido y Resend Email API mediante n8n. El portal legacy es simulado por diseño. Los resultados de una prueba con mocks deben identificarse como tales y se revisan conforme al gate aplicable.

## Parámetros delegados a IMP-002

| ADR | Elaboración contractual posterior |
|---|---|
| [D01](../architecture/adr/d01-procesamiento-ia.md) | Timeout, cantidad de reintentos, clasificación de errores, espera y contrato de progreso y recuperación. |
| [D02](../architecture/adr/d02-versionamiento-y-atomicidad.md), [D08](../architecture/adr/d08-persistencia-sqlite.md) | Identidad de revisión, versión esperada, unicidad de tarea, esquema mínimo, migraciones, eventos y límite transaccional. Dejar la persistencia requerida disponible antes o durante IMP-019. |
| [D03](../architecture/adr/d03-autenticacion-jwt.md), [D04](../architecture/adr/d04-asignacion-evaluadores.md) | Autenticación, expiración, caché de sesión, autorización por recurso y reglas contractuales de asignación, visibilidad y auditoría. |
| [D05](../architecture/adr/d05-idempotencia-rpa.md), [D07](../architecture/adr/d07-notificaciones-outbox.md), [D16](../architecture/adr/d16-resend-email-api.md) | Tiempos de lease, contratos de claim, resultado, reintento y conciliación, identidades técnicas, idempotencia del despacho y del proveedor, registro de incertidumbre y evidencia de aceptación por Resend. |
| [D06](../architecture/adr/d06-reglas-monetarias-y-documentales.md) | Esquemas, representación monetaria, precisión intermedia, cálculo de partidas y representación de coincidencias. Mantener el tratamiento funcional aprobado y elevar toda nueva política. |
| [D09](../architecture/adr/d09-gemini-y-extraccion.md) | Esquemas por clase, evidencia, errores y versionamiento, incluida la cobertura de DOC-R01. |
| [D12](../architecture/adr/d12-alcance-obligatorio.md), [D13](../architecture/adr/d13-operaciones-api.md) | Representación del máximo de archivo y validación de páginas. Inventario OpenAPI, controles, errores y justificación de operaciones adicionales para aprobación. |

El diseño completo del protocolo de medición pertenece a IMP-032/034 y a sus unidades de instrumentación, conforme a D11. El cierre interno de IMP-001 habilita exclusivamente el diseño y revisión de IMP-002 bajo la autorización registrada en el handoff.

## Verificaciones delegadas a IMP-003 y comprobaciones posteriores

| Evidencia | Responsable y condición |
|---|---|
| Ambientes y capacidades | IMP-003 registra versiones compatibles y capacidades de Windows/UiPath, navegador y extensión, Python, Node, Docker, Git y acceso GitHub/GHCR. La selección definitiva de versiones requiere también licenciamiento y pruebas en las unidades responsables. [D15](../architecture/adr/d15-stack-tecnologico.md) |
| Gemini | Candidato vigente `gemini-3.1-flash-lite`, con preferencia por thinking `minimal`, bajo consumo, Structured Outputs y cuota gratuita. Se observaron dos smokes sintéticos documentados con el modelo efectivo. La selección definitiva conserva como entradas la cuota y la compatibilidad de los esquemas completos. [D09](../architecture/adr/d09-gemini-y-extraccion.md) · [Evidencia Gemini](../evidence/IMP-003/gemini.md) |
| Proveedores de automatización | IMP-003 comprueba UiPath atendido y Resend bajo su autorización. La ejecución del flujo completo y la evidencia n8n, portal y correo corresponden a IMP-023/025 y sus gates. [D05](../architecture/adr/d05-idempotencia-rpa.md) · [D16](../architecture/adr/d16-resend-email-api.md) |
| PyMuPDF | IMP-003 verifica la versión y licencia del paquete, avisos y textos, obligaciones del software integrado, acceso de equipo/docente y cualquier entrega vía GitHub/GHCR. Informar incompatibilidades antes de distribuir. [D10](../architecture/adr/d10-licencia-pymupdf.md) |
| SQLite y WAL | Registrar en IMP-003 la versión y capacidades observables. Antes de habilitar WAL, verificar además volumen efectivo, concurrencia y recuperación en las unidades responsables. Mantener el diario tradicional como punto de partida. [D08](../architecture/adr/d08-persistencia-sqlite.md) |

## Fuentes ausentes, riesgos y bloqueos

| Asunto | Evidencia y condición de resolución | Responsable |
|---|---|---|
| Rúbrica académica | Excepción expresa aceptada para el cierre interno de IMP-001. Sigue pendiente recuperar y verificar la fuente para la evaluación académica externa. | Responsable del proyecto y docente cuando corresponda |
| TXT de instrucciones | `Texto pegado(20261207-160629).txt` está citado en el preámbulo y ausente del paquete inspeccionado. El alcance interno deriva de D12 y de la autorización, no de una reconstrucción del TXT. | Responsable del proyecto |
| Nombre del Word | El roadmap refiere `DocuFlow_AI_Especificacion_del_Proyecto.docx`. Se verificó el archivo disponible `Info del proyecto.docx` contra su manifiesto. Identidad binaria con el nombre citado sin verificar. Obtener esa copia si la comparación es necesaria. | Responsable del proyecto |
| Integración y licencia | Preflight y licencia pendientes de evidencia, con impacto en GATE-00. Resolver disponibilidad de cuentas, cuotas, compatibilidad y acceso conforme a IMP-003. | Responsable de preflight y responsable del proyecto |
| Concurrencia y migración | Los riesgos de aprobación sin tarea, resultados obsoletos y recuperación se prueban en las unidades dependientes. La persistencia mínima RPA debe existir como condición de IMP-019. | Responsables de IMP-002, IMP-019 y pruebas dependientes |
| Cierre e integración | IMP-001 cerrada internamente por autorización expresa tras revalidación. La integración Git y la verificación académica permanecen pendientes. El handoff conserva la evidencia. | Responsable del proyecto |

[Resultado de T-IMP-001 y handoff](../handoffs/IMP-001.md)
