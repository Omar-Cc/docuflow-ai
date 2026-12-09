# IMP-001 — Ajustes complementarios al roadmap preservado

La autoridad de cada ajuste es su ADR enlazado. Esta hoja se consulta junto con la planificación original al preparar trabajo posterior. Conserva los IDs, textos y grafo publicados. La revisión versionada de la planificación, si se solicita, deberá conservar el baseline original y regenerar sus derivados bajo verificación.

| Referencia de la planificación | Ajuste autorizado | ADR y unidades afectadas |
|---|---|---|
| §3 D01, ficha IMP-013 y pantallas de progreso | Conservar los 11 estados. Recuperación IA por tarea persistente, reintentos transitorios limitados y reintento manual del administrador. Ignorar resultados obsoletos. | [D01](adr/d01-procesamiento-ia.md). IMP-002, IMP-013, IMP-017/018, IMP-031/032. |
| §3 D02, IMP-019/022/023 y grafo §9 | IMP-019 crea la única tarea persistente en la transacción de aprobación. IMP-022 administra tareas existentes. IMP-023 usa únicamente tareas confirmadas. La persistencia mínima queda disponible antes o durante IMP-019. | [D02](adr/d02-versionamiento-y-atomicidad.md). [IMP-002](../roadmap/units/PH-00/IMP-002.md), [IMP-019](../roadmap/units/PH-04/IMP-019.md), [IMP-022](../roadmap/units/PH-05/IMP-022.md), [IMP-023](../roadmap/units/PH-05/IMP-023.md), IMP-024/032. |
| §3 D03, IMP-008/009 y TC-01 | Fijar JWT 15 min, cliente en memoria, sin refresh token, logout cliente y consulta de estado activo y permisos vigentes por solicitud. | [D03](adr/d03-autenticacion-jwt.md). IMP-002, IMP-008/009, IMP-027/031/032. |
| §3 D04 e IMP-010/027 | Permitir expediente sin asignar si falta evaluador activo. Dar gestión administrativa según matriz y auditar reasignaciones. | [D04](adr/d04-asignacion-evaluadores.md). IMP-002, IMP-008/010, IMP-018/019/020, IMP-027/032. |
| §3 D05, §18 TC-16–18 e IMP-022/023 | Claim atómico, intento vigente, credenciales separadas, conciliación por código y confirmación real. Aplicar a la tarea existente de D02. | [D05](adr/d05-idempotencia-rpa.md). IMP-002/003, IMP-021/022/023/026/032. |
| §3 D06, TC-08/09 y §19 EX-08/20 | Sustituir en los criterios derivados la propuesta de bloqueo por alerta y revisión documentada. Aplicar reglas monetarias precisas, partidas de DOC-C01 y vigencia a la decisión en Lima. EX-08 debe comprobar alerta y revisión. | [D06](adr/d06-reglas-monetarias-y-documentales.md). IMP-002, IMP-010, IMP-014–017/019/032/034. |
| §3 D07, §18 TC-19/20 e IMP-024/025 | Mantener ciclo separado, despacho idempotente por evento y conciliación antes de reenviar. Preservar la distinción aceptación/recepción. | [D07](adr/d07-notificaciones-outbox.md). IMP-002/003, IMP-024/025/026/029/032/034. |
| §3 D08 e IMP-005/013/031 | Un proceso y ejecutor secuencial. Diario tradicional inicial. WAL sujeto a versión, volumen, concurrencia y recuperación. | [D08](adr/d08-persistencia-sqlite.md). IMP-002/003, IMP-005/007/011/013/019/022/024/031/033. |
| §2 A05, §3 D09 e IMP-014 | Añadir cobertura de DOC-R01 con `reimbursement-request-extractor.v1`. La selección del modelo sigue al preflight y los contratos preservan validación y evidencia. | [D09](adr/d09-gemini-y-extraccion.md). IMP-002/003, IMP-014, IMP-017/018/031/032/034. |
| §3 D10, IMP-003 y GATE-00 | Registrar la elección PyMuPDF bajo GNU AGPL v3 por separado de la conformidad del uso y distribución. | [D10](adr/d10-licencia-pymupdf.md). IMP-003, IMP-014/033/035. |
| §19 y GATE-08 | Mantener ocho metas. Preparar 20 casos iniciales con reparto 10/10. Distinguir los tres niveles de detección y definir el caso principal antes de medir. | [D11](adr/d11-evaluacion-experimental.md). IMP-029/032/034/035. |
| §4.9, §17 y GATE-06/08 | P0/P1 exigibles para MVP completo por autorización interna. P2 postergado. Separar límites y requisitos obligatorios de metas experimentales. La rúbrica externa sigue sin verificar. | [D12](adr/d12-alcance-obligatorio.md). IMP-002, IMP-011, IMP-027–030/032/034/035. |
| §3 contratos adicionales y CA-IMP-002 | Preservar los 21 pares método y ruta. GET /health y GET /metrics quedan fuera de /api/v1. Someter los añadidos a aprobación individual. | [D13](adr/d13-operaciones-api.md). IMP-002 y las unidades consumidoras de contratos, incluidas IMP-005/008/029/032. |
| Ficha IMP-001 y §14 | Usar `docs/architecture/adr/` como ruta canónica y referenciarla desde el registro preliminar. | [D14](adr/d14-ubicacion-adr.md). IMP-001/002/004 y handoffs posteriores. |
| §3 lista de herramientas e IMP-005/006 | Aplicar el catálogo explícito de D15. El router autorizado es TanStack Router. Elegir versiones con evidencia y adoptar según necesidad. | [D15](adr/d15-stack-tecnologico.md). IMP-002–007/014/031/032/033. |
| Word §14.2/RF-025, roadmap §3 D07, IMP-003 PF-22, IMP-024/025 y GATE-05 | Modificación posterior al cierre interno de IMP-001. Usar Resend Email API mediante n8n como único transporte. Mantener los tres workflows, outbox, estados independientes y las 21 operaciones originales. Contrato e indicador de aceptación quedan en revisión. | [D16](adr/d16-resend-email-api.md). IMP-002/003, IMP-024–026/029/032/034. |

## Orden y criterio de entrega de la tarea RPA

1. **IMP-002** especifica revisión aprobada, tarea única, esquema mínimo, eventos, controles de concurrencia y límite de la transacción. Su contrato es una precondición para las unidades consumidoras.
2. **Antes o durante IMP-019**, la persistencia y migración mínimas deben permitir crear la tarea vinculada en la misma transacción que la aprobación. La disponibilidad del esquema es una condición de IMP-019. No se introduce una dependencia de IMP-019 respecto a IMP-022.
3. **IMP-019** crea la tarea y registra aprobación, transiciones y eventos en una sola confirmación. Una reversión revierte el conjunto.
4. **IMP-022** reclama, procesa resultados y controla reintentos sobre tareas persistidas por IMP-019. Los eventos de aprobación sirven para trazabilidad y consumo autorizado. La creación de tarea ya ocurrió en IMP-019.
5. **IMP-023** opera con una tarea confirmada y concilia en el portal antes de repetir un registro incierto. El flujo conserva las dependencias de IMP-021 y del preflight de IMP-003.

Las relaciones IMP-019 → IMP-022 → IMP-023 del grafo §9 permanecen válidas. La precondición añadida es la disponibilidad de la persistencia mínima en IMP-019. En la revisión de GATE-04/05, la evidencia prevista debe cubrir una aprobación con tarea atómica, reversión sin tarea parcial y consumo después de la confirmación. La evidencia real se producirá en las unidades correspondientes.

- [Grafo original §9](../roadmap/sections/09-grafo-dependencias.md) y [orden §21](../roadmap/sections/21-orden-prompts.md).
- [Quality Gates §15](../roadmap/sections/15-quality-gates.md) y [pruebas previstas §18](../roadmap/sections/18-pruebas-e2e.md).
- [Baseline](../domain/imp-001-baseline.md) y [matriz de ADR](adr/README.md).
