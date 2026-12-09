# Decisiones arquitectónicas de DocuFlow AI

D01–D11 conservan los identificadores de la planificación original. D12–D15 amplían el registro mediante aprobación expresa de IMP-001.3. La autoridad de aprobación de los 15 ADR es el responsable del proyecto DocuFlow AI. La aprobación y la ratificación de D10 constan en la instrucción IMP-001.3 §2 del **9 de diciembre de 2026**, hora de America/Lima. D10 también tiene una autorización previa ese día en IMP-001.2, conservada en el [registro histórico](../../IMP-001-registro-decisiones.md).

La auditoría inicial de IMP-001.1 y la matriz de IMP-001.2 son antecedentes de análisis de la conversación. La instrucción IMP-001.3 es la evidencia de adopción de D01–D09 y D11–D15 y de ratificación de D10. La aprobación documentada fija las decisiones y deja las comprobaciones indicadas en cada ADR pendientes de evidencia.

D16 es una modificación posterior al cierre interno de IMP-001, autorizada expresamente durante IMP-003.3. Cambia el transporte de notificaciones de D07 y D15. Conserva el resto de esas decisiones y los ADR originales como historial.

| ADR | Origen | Estado | Decisión | Condición o trabajo posterior |
|---|---|---|---|---|
| [D01](./d01-procesamiento-ia.md) | Original | Aprobado | 11 estados públicos, tareas IA persistentes y reintentos acotados. | Parámetros y contrato de reintento. |
| [D02](./d02-versionamiento-y-atomicidad.md) | Original | Aprobado | Revisión inmutable y aprobación, transiciones, eventos y tarea RPA en una transacción. | Contrato transaccional y persistencia mínima disponible en IMP-019. |
| [D03](./d03-autenticacion-jwt.md) | Original | Aprobado | JWT de 15 min en memoria. Permisos y cuenta activa por solicitud. | Contrato de sesión. Riesgo residual aceptado. |
| [D04](./d04-asignacion-evaluadores.md) | Original | Aprobado | Evaluador activo por tipo, expediente sin asignación y reasignación auditada. | Asignación y visibilidad en contrato. |
| [D05](./d05-idempotencia-rpa.md) | Original | Aprobado | Claim exclusivo, intentos vigentes y confirmación real del portal. | Lease, autenticación y contratos. Preflight de UiPath. |
| [D06](./d06-reglas-monetarias-y-documentales.md) | Original | Aprobado | PEN, reglas monetarias, partidas, alerta de duplicidad revisada y vigencia en Lima. | Representación, precisión intermedia, cálculo y esquemas. |
| [D07](./d07-notificaciones-outbox.md) | Original | Aprobado | Outbox SQLite, despacho idempotente y conciliación de resultado incierto. | Contrato de notificación. Transporte vigente según D16. |
| [D08](./d08-persistencia-sqlite.md) | Original | Aprobado | Un proceso, ejecutor secuencial y diario tradicional. | Versiones y eventual habilitación de WAL condicionada. |
| [D09](./d09-gemini-y-extraccion.md) | Original | Aprobado | Gemini, esquemas por clase, evidencia y extractor DOC-R01. | Modelo tras IMP-003 y esquemas en IMP-002. |
| [D10](./d10-licencia-pymupdf.md) | Original | Aprobado | PyMuPDF bajo GNU AGPL v3. | Cumplimiento, versión y modalidades de acceso y entrega pendientes. |
| [D11](./d11-evaluacion-experimental.md) | Original | Aprobado | Ocho metas, 20 expedientes y denominador principal por caso. | Protocolo completo y resultados pendientes. |
| [D12](./d12-alcance-obligatorio.md) | Adicional | Aprobado | P0 y P1 internos para MVP completo. P2 postergado. | Verificación de rúbrica externa pendiente. |
| [D13](./d13-operaciones-api.md) | Adicional | Aprobado | Conservar las 21 operaciones API. Ampliaciones sujetas a aprobación. | Contrato OpenAPI en IMP-002. |
| [D14](./d14-ubicacion-adr.md) | Adicional | Aprobado | ADR canónicos en esta carpeta. Registro preliminar histórico. | Aplicar los enlaces en handoffs posteriores. |
| [D15](./d15-stack-tecnologico.md) | Adicional | Aprobado | Catálogo explícito, incluido TanStack Router. | Versiones condicionadas a preflight, licencias, compatibilidad y pruebas. |
| [D16](./d16-resend-email-api.md) | Posterior a IMP-001 | Aprobado | Resend Email API como único canal de notificaciones, operado por n8n. | Preflight externo y aprobación del contrato técnico pendientes. |

- [Baseline consolidado](../../domain/imp-001-baseline.md).
- [Ajustes complementarios al roadmap](../imp-001-ajustes-roadmap.md).
- [Handoff y evidencia de IMP-001](../../handoffs/IMP-001.md).
