# DocuFlow AI — Master Development Roadmap E2E

**Versión de planificación:** 1.0 · 7 de diciembre de 2026  
**Producto:** MVP 1.0 · Proyecto final de Herramientas de Desarrollo Profesional TIC  
**Estado:** propuesta de planificación pendiente de aprobación y preflight; no certifica implementación.  
**Documento normativo:** `DocuFlow_AI_Especificacion_del_Proyecto.docx`, apartados 1–17, incluidos los cuatro diagramas incrustados.  
**Instrucción de trabajo:** `Texto pegado(20261207-160629).txt`, secciones 1–18.  
**Destino sugerido en el repositorio:** `docs/roadmap/master-development-roadmap.md`.

## 1. Resumen ejecutivo

DocuFlow AI moderniza la recepción, validación, revisión y registro de dos trámites empresariales ficticios: DF-01 (reembolso de gastos, Finanzas) y DF-02 (adquisición de bienes, Compras). El desarrollo seguirá un monolito modular FastAPI/SQLite, React/TypeScript y servicios complementarios: Gemini multimodal, robot atendido UiPath sobre Windows, portal legacy independiente, n8n/SMTP real y Prometheus/Grafana. No se desarrollará un chatbot ni un SaaS multiempresa. El backend conserva la autoridad sobre reglas, permisos, estados y auditoría; la IA interpreta documentos y redacta observaciones, pero el evaluador decide.

El roadmap contiene nueve fases, 35 unidades y nueve gates; la numeración es estable. Cada unidad podrá transformarse posteriormente en un prompt independiente. Se construirá por cortes verticales: entorno mínimo → recepción de ambos trámites → análisis y validación → decisión humana → registro y comunicación reales → observabilidad → validación y liberación. Las tareas de infraestructura, pruebas, seguridad y documentación se inician temprano.

Cobertura normativa: 12 módulos P0/P1 (MOD-01–12), 33 RF obligatorios (RF-001–033), 18 RNF y 35 reglas (20 generales, 8 de reembolso, 7 de adquisición). MOD-13/14 y RF-034/035 son P2 y no bloquean la liberación. No se omiten P1 para declarar el MVP completo. Los estados e indicadores de la especificación se conservan.

**Límite de viabilidad:** dos días es una restricción exigente, no una garantía. El roadmap completo exige integración real, credenciales, al menos dos implementadores y pruebas. La estrategia de contingencia es presentar el último incremento validado y reportar los faltantes; nunca llamar al prototipo parcial MVP 1.0 completo. No se ha inspeccionado ningún repositorio ni ejecutado los servicios; todos los estados iniciales se basan en esta ausencia de evidencia.

## 2. Auditoría técnica de la especificación

Se revisaron los 17 apartados y las figuras de arquitectura, estados, entidades y notificación. Las figuras confirman que UiPath es externo al entorno Docker, la subsanación regresa a Presentado, el error RPA se recupera vía reintento, los resultados de extracción dependen del documento y la notificación se canaliza por n8n/SMTP. Los diagramas son conceptuales, no contratos implementables. No se identifica todavía un estado de error de IA, una relación explícita entre cada intento y la revisión del expediente, ni un callback en el diagrama SMTP; el texto sí exige recuperación y trazabilidad. Los siguientes hallazgos no son defectos verificados en código.

| ID | Criticidad | Evidencia y hallazgo | Consecuencia | Tratamiento / unidad |
|---|---|---|---|---|
| A01 | Crítico | §§7,10,15: error Gemini y recuperación requeridos; estados públicos no tienen Error IA. | Expedientes atascados tras reinicio. | D01; tarea IA persistente con estado independiente, IMP-013. |
| A02 | Crítico | §§7–8: aprobado y pendiente de registro son estados sucesivos; no se define atomicidad ni revisión aprobada. | Aprobación duplicada o job perdido. | D02; transiciones, evento durable y unicidad, IMP-019/022. |
| A03 | Crítico | §§6,15: RF-033 exige usuarios/asignación; faltan endpoints de alta/edición/asignación; RF-001 pide cerrar sesión sin contrato. | RBAC incompleto o UI inventando rutas. | D03/D04; contrato IMP-002 y gestión IMP-008/027. |
| A04 | Crítico | §§14–15: claim/result/retry sin autenticación técnica, lease ni esquema de resultado. | Duplicidad, tareas secuestradas, callbacks falsos. | D05; IMP-022/023. |
| A05 | Alto | §13: hay cinco clases documentales pero falta extractor de DOC-R01 en tabla de prompts. | Reembolso no puede contrastar monto/solicitante de solicitud. | Añadir `reimbursement-request-extractor.v1` como propuesta explícita; IMP-014. |
| A06 | Alto | §§2,8: DOC-C01 enumera área/solicitante/justificación/monto, pero RN-C03 requiere comparar productos y cantidades. | Regla imposible sin datos del pedido. | D06; ampliar esquema DOC-C01 con partidas sin añadir documento; IMP-002/016. |
| A07 | Alto | §§8,11: alerta por comprobante duplicado sin clave comercial, severidad ni criterio de liberación. | Hash no identifica imágenes distintas del mismo comprobante. | D06; clave normalizada, revisión humana y política de bloqueo; IMP-015. |
| A08 | Alto | §§7–8,11: corrección humana y subsanación requieren versiones; no se define revisión, resultados efectivos ni concurrencia. | Evaluación basada en archivos anteriores. | D02; snapshot, versión optimista y validación nueva; IMP-011/019. |
| A09 | Alto | §§14–15: callbacks SMTP existen, pero no se especifica entrega durable, idempotencia ni resultado incierto. | Correo perdido, duplicado o trámite revertido. | D07; outbox, callback e incertidumbre explícita; IMP-024/025. |
| A10 | Alto | §§4,10,16: SQLite con tareas paralelas y archivos separados; no se define estrategia de persistencia o recuperación. | SQLITE_BUSY, huérfanos, pérdida al reiniciar. | D08; un proceso escritor coordinado, transacciones breves, leases, backup/restore; IMP-005/011/031. |
| A11 | Alto | §§10,13: documentos no confiables, pero faltan límites de prompt, evidencia de campo y política de privacidad. | Inyección documental, extracción inventada, fuga de datos. | D09; schemas estrictos, datos ficticios, null y referencias; IMP-014/031. |
| A12 | Alto | §§14,16: robot Windows atendido depende de sesión, extensión, permisos y licencia; SMTP real y Gemini de credenciales/cuota. | Integración real puede bloquear entrega. | Preflight temprano IMP-003; no sustituir evidencia real por mocks. |
| A13 | Alto | §3 y selección tecnológica: PyMuPDF con licencia AGPL o comercial, repositorio privado académico. | Posible obligación de licencia; uso privado no resuelve por sí solo. | D10; revisar condiciones y aprobación antes de distribuir; IMP-001/003. |
| A14 | Medio | §§1,17: detección de requisitos faltantes y detección de incumplimientos tienen distinto universo. | Indicador ambiguo. | Medir faltantes por separado y reportar el indicador amplio; IMP-034. |
| A15 | Medio | §§10,17: metas de latencia no definen carga, dispositivo, número de llamadas ni mediana. | Medición irreproducible. | D11; protocolo de pruebas congelado; IMP-034. |
| A16 | Medio | §§12,15: navegación incluye notificaciones y gestión, pero no todos los endpoints; no se concreta refresh/polling. | Vistas sin datos reales. | Contratos adicionales mínimos; IMP-002/026/027. |
| A17 | Medio | §§3–5: módulos P1 observabilidad y dashboard, pero no se define catálogo de series ni fuente de estados actuales. | Conteos erróneos tras reinicio. | Métricas agregadas y gauges reconciliados; IMP-029/030. |
| A18 | Bajo | §§3,5: exportaciones y agente conversacional P2. | Sobreingeniería si se integran al camino crítico. | Excluir de release, mantener backlog. |

**Verificación externa complementaria, no sustituto de la fuente:** SQLite documenta un solo escritor simultáneo en WAL (https://www.sqlite.org/wal.html); comprobar la versión de SQLite incluida y aplicar correcciones de estabilidad antes de habilitar WAL. UiPath describe la ejecución atendida en modo usuario en Windows (https://docs.uipath.com/robot/standalone/latest/admin-guide/according-to-deployment); la disponibilidad de licencia y extensión debe comprobarse localmente. PyMuPDF informa licencia AGPL/comercial (https://pymupdf.readthedocs.io/en/latest/about.html). Gemini documenta salidas estructuradas (https://ai.google.dev/gemini-api/docs/structured-output); su soporte real debe verificarse para el modelo elegido. No se fija una versión/modelo ni se afirma cuota disponible.

## 3. Decisiones pendientes y recomendaciones

**Establecidas:** DF-01 y DF-02; aprobación humana; monolito modular; REST/OpenAPI; SQLite/volúmenes; PyMuPDF; Gemini único proveedor; UiPath atendido; portal legacy simulado; n8n con SMTP real; tres roles; JWT/Argon2id; GitHub privado; Docker Compose local, CI/CD y GHCR; Prometheus/Grafana; cAdvisor opcional; chatbot y exportaciones postergados. Se conserva el stack acordado, incluidas SQLAlchemy, Alembic, Vite, React-PDF, Pytest, Vitest, Testing Library, Playwright, Ruff, ESLint, Prettier, Trivy y Dependabot. Las herramientas de soporte ya recomendadas (Uvicorn, Pydantic Settings, HTTPX, TanStack Query, React Router, React Hook Form, Zod, google-genai, Pillow, PyJWT, argon2-cffi y prometheus-client) se validarán en el arranque; no se agregan servicios nuevos.

Las siguientes propuestas requieren aprobación registrada en IMP-001/002. No se presentan como cambios ya autorizados.

| ID | Decisión propuesta | Justificación / impacto | Responsable de aprobación |
|---|---|---|---|
| D01 | Conservar los 11 estados públicos; añadir `processing_jobs` con pending/running/succeeded/failed, intento, lease, revisión y causa sanitizada. En fallo IA, expediente queda En procesamiento IA con señal de error y reintento autorizado. | RNF-011/018 sin nuevo estado público ni cola externa; si equipo prefiere retornar a Presentado, modificar ADR antes de código. | Equipo técnico |
| D02 | Revisión documental inmutable por envío/subsanación; originales versionados, correcciones en capa separada; aprobación y evento outbox en una transacción; historial de Aprobado y Pendiente de registro incluso si ambas transiciones son inmediatas. Reintentos no borran aprobación. | Evita carreras y garantiza RN-006/010/011/015–020. | Equipo técnico/funcional |
| D03 | Sesión JWT de corta duración, token en memoria como opción MVP; cerrar sesión elimina token y caché cliente; no prometer revocación inmediata de tokens emitidos sin mecanismo servidor. Si se exige revocación, usar jti revocado en DB hasta expirar. | RF-001 y RNF-004; acuerdo explícito sobre semántica de logout. | Equipo técnico |
| D04 | Asignación inicial por tipo a evaluador activo configurado; admin puede reasignar expedientes no resueltos, crear/activar/desactivar usuarios; sin auto-registro. Admin puede evaluar conforme matriz, solicitante solo recursos propios. | Cubre RF-033 con complejidad baja. | Equipo funcional |
| D05 | Credenciales técnicas distintas para UiPath y n8n; claim atómico con lease/attempt ID; buscar expediente en portal antes de registrar; reconciliar resultados inciertos antes de retry. | Evita duplicidad y callbacks de otro intento. | Equipo técnico |
| D06 | 1 comprobante/1 cotización, PEN y Decimal con tolerancia S/0.01 como baseline propuesto del §8; añadir partidas a solicitud de compra; fecha de vigencia inclusiva en zona Lima; normalización de SKU/nombre/unidad; clave de comprobante RUC+serie+número+tipo cuando disponible. Duplicado confirmado bloquea hasta resolución documentada, indicio requiere revisión. Definir impuestos/redondeo y casos sin serie en contrato. | Completa RN-R02–R08 y RN-C02–C07 sin añadir trámites. | Equipo funcional |
| D07 | Outbox SQLite y estados independientes para correo; entrega al menos una vez con deduplicación por event ID donde sea posible. Si SMTP fue aceptado pero callback se perdió, estado incierto y conciliación manual, no reenvío ciego. | SMTP no garantiza exactamente una vez; preservar RN-019. | Equipo técnico |
| D08 | Un proceso Uvicorn y worker interno secuencial; modo WAL solo con versión SQLite validada, FK, busy timeout y transacciones breves; nunca llamada de red dentro de transacción. Cada sistema tiene su propio volumen. | Simplifica concurrencia sin Redis/Celery. | Equipo técnico |
| D09 | Modelo Gemini configurable, único proveedor; documentos sintéticos, esquemas por clase, evidencia página/campo, null en desconocidos; no ejecutar instrucciones del documento, sin herramientas de acción. Observación generada por IA no modifica reglas. | Privacidad y no alucinación absoluta: validación y evaluación siguen siendo necesarias. | Equipo técnico |
| D10 | Verificar licencia PyMuPDF y autorización académica. Si no es compatible con condiciones de distribución, solicitar cambio formal de librería o licencia, no sustituirla de forma silenciosa. | Restricción de repositorio privado. | Equipo / docente si aplica |
| D11 | Congelar protocolo de medición (n, modelo, carga, equipo, definición de simple), umbrales originales y criterio de aceptación de desviaciones. No reducir metas sin aprobación. | Evita resultados no comparables. | Equipo / docente si aplica |

### Contratos mínimos adicionales a aprobar (no son endpoints originales)

Todos bajo `/api/v1`, con OpenAPI, ejemplos, códigos 401/403/404/409/422/503 y estructura de error común. Las rutas exactas pueden cambiar en IMP-002, no en implementaciones posteriores sin ADR.

| Método y ruta propuesta | Propósito |
|---|---|
| POST `/auth/logout` | Solo si se adopta revocación servidor; si se elige logout cliente, documentar explícitamente. |
| PATCH `/expedients/{id}` | Editar borrador con versión esperada, no estado arbitrario. |
| GET `/expedients/{id}/documents` | Metadatos y versiones autorizadas. |
| GET `/expedients/{id}/processing` | Estado de tarea, avance, error/reintento. |
| GET `/expedients/{id}/extractions` | Resultados efectivos y originales autorizados. |
| GET `/expedients/{id}/notifications` | Historial de correos autorizado. |
| GET `/rpa/jobs` | Bandeja de tareas para administrador, sin credenciales. |
| GET/POST `/users`; PATCH `/users/{id}` | Administración mínima. |
| PATCH `/expedients/{id}/assignment` | Reasignación autorizada. |

No se necesitan endpoints adicionales para reenvío de subsanación: reutilizar `submit` sobre Observado; `process` representa inicio/reintento autorizado, idempotente por revisión. Filtros y paginación se agregan como parámetros al listado existente. Los 21 endpoints base del §15 se preservan. Contratos internos: `ExpedientSubmitted`, `ReviewDecided`, `RpaRegistered`, `NotificationRequested`; cada evento incluye event_id, expediente, revisión, tipo, timestamp, correlation_id, versión; notificaciones llevan solo información mínima y destinatario autorizado. No se comparten credenciales del usuario con robots.

## 4. Principios y restricciones

1. **Single source of truth:** documento original + ADR aprobados; cambios al alcance, reglas o contratos mediante revisión explícita. El código no sustituye los requisitos.
2. **Backend autoritativo:** toda transición y autorización se verifica en servidor; React muestra y solicita acciones; Gemini no decide ni ejecuta RPA. n8n/UiPath no acceden a SQLite de DocuFlow.
3. **Contratos primero:** esquemas OpenAPI, enum de estado, roles, errores, payloads IA/RPA y eventos versionados antes de trabajo paralelo.
4. **Persistencia:** SQLite, volúmenes, originales inmutables, separación entre extracción original y correcciones, job durable, auditoría y reintento controlado.
5. **Seguridad por defecto:** datos ficticios, límites 10 MB/10 páginas, autorización por recurso, secretos fuera de Git, servicios administrativos en loopback, callback técnico autenticado, sanitización de logs. No se promete producción pública.
6. **Integración real y simulación distinguibles:** mocks para CI; comprobación real para Gemini, UiPath y SMTP. Portal legacy simulado es el destino RPA real del prototipo.
7. **Mantenibilidad pragmática:** módulos y servicios sin ceremonial excesivo, sin microservicios, Redis, Celery, WebSockets, Kubernetes, RAG ni Orchestrator. Polling TanStack Query.
8. **Calidad incremental:** unit/contract tests, revisión, evidencia y actualización de estado con cada unidad. Ningún gate es aprobado por declaración del agente.
9. **Definición de prioridad:** P0 flujo esencial; P1 obligatorio para release según instrucción actual; P2 diferido. Las unidades transversales P0 no convierten P2 en obligatorio.

## 5. Mapa general del roadmap

| Fase | Resultado | Bloques | Gate |
|---|---|---|---|
| PH-00 Project Definition | Baseline y contratos | B01 alcance; B02 contratos; B03 preflight | GATE-00 |
| PH-01 Engineering Foundation | Aplicación mínima reproducible | B01 repo; B02 backend; B03 frontend; B04 DevOps | GATE-01 |
| PH-02 Identity & Document Intake | Borradores de ambos trámites | B01 identidad; B02 catálogo; B03 documentos/ingreso | GATE-02 |
| PH-03 Intelligent Document Processing | Expedientes analizados y validados | B01 jobs; B02 Gemini; B03 reglas; B04 orquestación/revisión | GATE-03 |
| PH-04 Human Review & Workflow | Decisión y subsanación | B01 backend; B02 interfaz | GATE-04 |
| PH-05 Business Automation | Registro y correos reales | B01 legacy; B02 RPA; B03 notificaciones; B04 seguimiento | GATE-05 |
| PH-06 Insights & Observability | Administración, métricas y dashboard | B01 negocio; B02 observabilidad | GATE-06 |
| PH-07 System Validation & Hardening | Sistema integrado seguro y reproducible | B01 seguridad; B02 pruebas; B03 release candidate | GATE-07 |
| PH-08 Release & Academic Delivery | Resultados y liberación | B01 medición; B02 entrega | GATE-08 |

## 6. Diagrama Mermaid del flujo maestro

```mermaid
flowchart TD
 A[PH-00 Alcance, contratos y preflight] --> G0{GATE-00}
 G0 --> B[PH-01 Repositorio, backend, frontend y CI]
 B --> G1{GATE-01}
 G1 --> C[PH-02 Identidad y recepción]
 C --> G2{GATE-02}
 G2 --> D[PH-03 IA, validaciones y análisis]
 D --> G3{GATE-03}
 G3 --> E[PH-04 Evaluación y subsanación]
 E --> G4{GATE-04}
 G4 --> F[PH-05 RPA y n8n SMTP]
 B --> L[Portal legacy - construcción anticipada]
 L --> F
 F --> G5{GATE-05}
 G5 --> H[PH-06 Dashboard, administración y Grafana]
 H --> G6{GATE-06}
 G6 --> I[PH-07 Hardening, E2E y despliegue]
 I --> G7{GATE-07}
 G7 --> J[PH-08 Indicadores y entrega]
 J --> G8{GATE-08}
 G8 --> R[MVP 1.0 validado]
```

Un gate bloquea **aceptar** una fase y activar dependencias no sustituidas por contratos. No prohíbe construir anticipadamente un componente independiente, como el portal, siempre que su contrato esté congelado; esa rama no cuenta como integrada hasta su gate. El preflight puede iniciarse sin esperar aprobación de todos los ADR; no se habilitan datos reales ni se declaran integraciones exitosas por adelantado.

## 7. Estructura detallada de fases y bloques


### PH-00 — Project Definition

- **PH-00-B01 — Alcance y ADR:** IMP-001 Consolidación del alcance y ADR bloqueantes.
- **PH-00-B02 — Contratos:** IMP-002 Contratos de dominio, datos e integración.
- **PH-00-B03 — Preflight:** IMP-003 Preflight de entorno y credenciales.

**GATE-00:** verificar los entregables y pruebas definidos en §15.

### PH-01 — Engineering Foundation

- **PH-01-B01 — Repositorio:** IMP-004 Repositorio, estándares y contexto persistente.
- **PH-01-B02 — Backend y datos:** IMP-005 Fundamentos FastAPI, persistencia y auditoría.
- **PH-01-B03 — Frontend y Design System:** IMP-006 Fundamentos frontend y Design System.
- **PH-01-B04 — DevOps temprano:** IMP-007 Compose y CI desde el primer incremento.

**GATE-01:** verificar los entregables y pruebas definidos en §15.

### PH-02 — Identity & Document Intake

- **PH-02-B01 — Identidad:** IMP-008 Autenticación y autorización de backend; IMP-009 Interfaz de autenticación y espacios por rol.
- **PH-02-B02 — Catálogo y expedientes:** IMP-010 Catálogo DF-01/DF-02 y expedientes en borrador.
- **PH-02-B03 — Custodia e ingreso:** IMP-011 Custodia documental, versiones y acceso seguro; IMP-012 Interfaz de ingreso de expedientes y documentos.

**GATE-02:** verificar los entregables y pruebas definidos en §15.

### PH-03 — Intelligent Document Processing

- **PH-03-B01 — Trabajos persistentes:** IMP-013 Presentación, trabajos IA persistentes y recuperación.
- **PH-03-B02 — Gemini y prompts:** IMP-014 Gemini, extracción híbrida y prompts versionados.
- **PH-03-B03 — Reglas de negocio:** IMP-015 Motor determinista DF-01 — Reembolsos; IMP-016 Motor determinista DF-02 — Adquisiciones.
- **PH-03-B04 — Orquestación y centro de revisión:** IMP-017 Orquestación de validaciones, observaciones y progreso; IMP-018 Centro de revisión documental — interfaz de análisis.

**GATE-03:** verificar los entregables y pruebas definidos en §15.

### PH-04 — Human Review & Workflow

- **PH-04-B01 — Decisión backend:** IMP-019 Corrección humana, decisión y subsanación en backend.
- **PH-04-B02 — Decisión y subsanación UI:** IMP-020 Interfaz de decisión, subsanación e historial.

**GATE-04:** verificar los entregables y pruebas definidos en §15.

### PH-05 — Business Automation

- **PH-05-B01 — Portal legacy:** IMP-021 Portal legacy independiente.
- **PH-05-B02 — RPA:** IMP-022 Cola RPA, claim, resultado y reintento; IMP-023 UiPath Attended Robot y reconciliación real.
- **PH-05-B03 — Notificaciones:** IMP-024 Despacho durable de notificaciones; IMP-025 n8n y notificaciones SMTP reales.
- **PH-05-B04 — Seguimiento:** IMP-026 Centro de automatización y notificaciones en interfaz.

**GATE-05:** verificar los entregables y pruebas definidos en §15.

### PH-06 — Insights & Observability

- **PH-06-B01 — Administración y negocio:** IMP-027 Administración de usuarios y asignaciones; IMP-028 Dashboard de negocio y filtros.
- **PH-06-B02 — Observabilidad:** IMP-029 Instrumentación Prometheus y reconciliación de métricas; IMP-030 Grafana y dashboards aprovisionados.

**GATE-06:** verificar los entregables y pruebas definidos en §15.

### PH-07 — System Validation & Hardening

- **PH-07-B01 — Hardening:** IMP-031 Hardening y recuperación del sistema.
- **PH-07-B02 — Suite E2E:** IMP-032 Suite integral E2E y matriz de pruebas.
- **PH-07-B03 — Despliegue y CI/CD:** IMP-033 Despliegue reproducible, CI/CD y GHCR.

**GATE-07:** verificar los entregables y pruebas definidos en §15.

### PH-08 — Release & Academic Delivery

- **PH-08-B01 — Medición:** IMP-034 Evaluación experimental de indicadores.
- **PH-08-B02 — Entrega:** IMP-035 Liberación MVP, documentación y demostración.

**GATE-08:** verificar los entregables y pruebas definidos en §15.


## 8. Catálogo completo de unidades de implementación

Los campos de requisitos de las fichas indican cobertura directa o transversal; el responsable primario de implementación está individualizado en §17. El estado inicial no presupone que exista el repositorio. Las dos unidades iniciales están listas para **iniciar la planificación o comprobación**, no para certificar resultados.

### IMP-001 — Consolidación del alcance y ADR bloqueantes

- **ID:** IMP-001
- **Nombre:** Consolidación del alcance y ADR bloqueantes
- **Fase / bloque:** PH-00-B01
- **Objetivo:** Obtener: ADR aprobados, baseline y lista de excepciones.
- **Alcance:** Cerrar semántica de estados, roles, límites, exclusiones, licencias y decisiones D01–D11; registrar aprobación humana.
- **Fuera de alcance:** No diseñar pantallas finales ni programar.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-12
- **Requisitos relacionados:** RF-001–RF-033; RNF-001–RNF-018
- **Reglas de negocio:** RN-001–RN-020, RN-R01–RN-R08, RN-C01–RN-C07
- **Dependencias:** Ninguna
- **Entradas:** Especificación original y rúbrica
- **Actividades:** Cerrar semántica de estados, roles, límites, exclusiones, licencias y decisiones D01–D11; registrar aprobación humana.
- **Componentes afectados:** docs/decisions, docs/domain
- **Entregables:** ADR aprobados, baseline y lista de excepciones.
- **Pruebas:** T-IMP-001: Revisión de contradicciones; validación de cada ID de la fuente.
- **Criterios de aceptación:** CA-IMP-001: Cada decisión crítica tiene responsable, evidencia y resolución explícita.
- **Definition of Done:** Ninguna aprobación supuesta; decisiones sin resolver impiden trabajos dependientes. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Humano + Codex
- **Paralelización:** 002 tras cierre; 003 en paralelo (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Ambigüedades de aprobación, licencia y proveedor IA.
- **Estado inicial:** Listo para comenzar la comprobación (acceso aún no verificado)

### IMP-002 — Contratos de dominio, datos e integración

- **ID:** IMP-002
- **Nombre:** Contratos de dominio, datos e integración
- **Fase / bloque:** PH-00-B02
- **Objetivo:** Obtener: OpenAPI, ER lógico, matriz de estados, payloads y fixtures de contrato.
- **Alcance:** Definir enums, transiciones, modelo lógico con FK, permisos por recurso, OpenAPI, esquemas IA, eventos n8n, contratos claim/result, errores y ejemplos versionados.
- **Fuera de alcance:** No implementar servicios ni generar prompts individuales.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-12
- **Requisitos relacionados:** RF-001–RF-033; RNF-003–RNF-008, RNF-010–RNF-013, RNF-016–RNF-018
- **Reglas de negocio:** RN-001–RN-020, RN-R01–RN-R08, RN-C01–RN-C07
- **Dependencias:** IMP-001
- **Entradas:** ADR aprobados y §§2,6–15
- **Actividades:** Definir enums, transiciones, modelo lógico con FK, permisos por recurso, OpenAPI, esquemas IA, eventos n8n, contratos claim/result, errores y ejemplos versionados.
- **Componentes afectados:** docs/contracts, docs/domain
- **Entregables:** OpenAPI, ER lógico, matriz de estados, payloads y fixtures de contrato.
- **Pruebas:** T-IMP-002: Validar esquemas y ejemplos; revisar integridad y transiciones; test de contrato estático.
- **Criterios de aceptación:** CA-IMP-002: Los 21 endpoints de origen y los contratos adicionales aprobados tienen entradas, salidas, roles y errores.
- **Definition of Done:** Contratos congelados y revisados; frontend y backend consumen la misma versión. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 003, luego 004 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Deriva de contratos y relaciones sin cardinalidad.
- **Estado inicial:** Bloqueado hasta aprobación de ADR de IMP-001

### IMP-003 — Preflight de entorno y credenciales

- **ID:** IMP-003
- **Nombre:** Preflight de entorno y credenciales
- **Fase / bloque:** PH-00-B03
- **Objetivo:** Obtener: Matriz de preflight con versiones, capacidades y errores sin secretos.
- **Alcance:** Comprobar Docker Desktop, Node/Python compatibles, Git, permisos GitHub/GHCR; validar API Gemini con PDF sintético, SMTP a destinatario autorizado, Studio/Robot y extensión navegador; registrar licencias y cuotas.
- **Fuera de alcance:** No enviar documentos reales ni desplegar infraestructura externa.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-05, MOD-08, MOD-09, MOD-12
- **Requisitos relacionados:** RF-009–RF-011, RF-021, RF-024–RF-026, RF-031–RF-032; RNF-009, RNF-011, RNF-017
- **Reglas de negocio:** RN-007, RN-018–RN-019
- **Dependencias:** Ninguna
- **Entradas:** Windows, Docker, GitHub, Gemini, SMTP, acceso UiPath
- **Actividades:** Comprobar Docker Desktop, Node/Python compatibles, Git, permisos GitHub/GHCR; validar API Gemini con PDF sintético, SMTP a destinatario autorizado, Studio/Robot y extensión navegador; registrar licencias y cuotas.
- **Componentes afectados:** Host Windows, cuentas, docs/evidence
- **Entregables:** Matriz de preflight con versiones, capacidades y errores sin secretos.
- **Pruebas:** T-IMP-003: Smoke real independiente por servicio, captura de estado y código HTTP/SMTP sin datos sensibles.
- **Criterios de aceptación:** CA-IMP-003: Cada proveedor tiene prueba real o bloqueo explícito y fecha de resolución; licencia PyMuPDF revisada.
- **Definition of Done:** No se etiqueta integración como exitosa por mocks; resolver bloqueos para gates correspondientes. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Humano
- **Paralelización:** 001,002 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Cuotas, autenticación, credenciales, instalación y licencia.
- **Estado inicial:** Listo para comenzar la comprobación (acceso aún no verificado)

### IMP-004 — Repositorio, estándares y contexto persistente

- **ID:** IMP-004
- **Nombre:** Repositorio, estándares y contexto persistente
- **Fase / bloque:** PH-01-B01
- **Objetivo:** Obtener: Repositorio reproducible y documentación base.
- **Alcance:** Crear monorepo privado, AGENTS.md, estructura docs, registro de tareas, convenciones, ramas, lockfiles, env.example, gitignore, linters; plantilla PR.
- **Fuera de alcance:** No escribir lógica de negocio ni publicar secretos.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-12
- **Requisitos relacionados:** No aplica directamente; RNF-008, RNF-014, RNF-017
- **Reglas de negocio:** No aplica directamente
- **Dependencias:** IMP-002
- **Entradas:** Contratos, permisos de GitHub
- **Actividades:** Crear monorepo privado, AGENTS.md, estructura docs, registro de tareas, convenciones, ramas, lockfiles, env.example, gitignore, linters; plantilla PR.
- **Componentes afectados:** Raíz, docs, .github
- **Entregables:** Repositorio reproducible y documentación base.
- **Pruebas:** T-IMP-004: Clonado limpio; comandos de lint y revisión de archivos ignorados.
- **Criterios de aceptación:** CA-IMP-004: README y AGENTS.md identifican contratos, comandos y límites de edición; lockfiles y controles básicos presentes.
- **Definition of Done:** Commit revisado, sin secretos, estado real registrado. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 005,006,007 después (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Acceso de colaboradores y conflicto de archivos comunes.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-005 — Fundamentos FastAPI, persistencia y auditoría

- **ID:** IMP-005
- **Nombre:** Fundamentos FastAPI, persistencia y auditoría
- **Fase / bloque:** PH-01-B02
- **Objetivo:** Obtener: Backend ejecutable, migración inicial, health y helpers de auditoría.
- **Alcance:** Configurar FastAPI/Uvicorn, SQLAlchemy, Alembic, Pydantic Settings, SQLite local, FK, transacciones cortas, logging estructurado, health y errores; base para auditoría, migraciones y tareas persistentes; definir hooks de métricas.
- **Fuera de alcance:** No exponer operaciones de negocio aún ni compartir SQLite con n8n.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-10, MOD-12
- **Requisitos relacionados:** RF-028; RNF-008, RNF-010, RNF-013, RNF-017
- **Reglas de negocio:** RN-020
- **Dependencias:** IMP-004
- **Entradas:** Modelo lógico, OpenAPI, convenciones
- **Actividades:** Configurar FastAPI/Uvicorn, SQLAlchemy, Alembic, Pydantic Settings, SQLite local, FK, transacciones cortas, logging estructurado, health y errores; base para auditoría, migraciones y tareas persistentes; definir hooks de métricas.
- **Componentes afectados:** backend/core, migrations, tests
- **Entregables:** Backend ejecutable, migración inicial, health y helpers de auditoría.
- **Pruebas:** T-IMP-005: Pytest de migración, FK, rollback, DB temporal, eventos auditables, error sanitizado.
- **Criterios de aceptación:** CA-IMP-005: Migración desde cero funciona; health responde; cambios atómicos no dejan auditoría inconsistente.
- **Definition of Done:** Pruebas verdes, esquema y migraciones revisados, sin datos reales. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 006,007,008,020 tras base (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Bloqueos SQLite, versión vulnerable, migraciones destructivas.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-006 — Fundamentos frontend y Design System

- **ID:** IMP-006
- **Nombre:** Fundamentos frontend y Design System
- **Fase / bloque:** PH-01-B03
- **Objetivo:** Obtener: Shell navegable, componentes y cliente REST tipado.
- **Alcance:** Inicializar React/Vite/TS, Tailwind, shadcn/ui, Router, TanStack Query, React-PDF, Recharts; layout por rol, componentes de formulario, estados loading/error/empty, cliente API y validación Zod.
- **Fuera de alcance:** No crear lógica de aprobación ni inventar endpoints.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-04, MOD-07, MOD-11
- **Requisitos relacionados:** RF-027; RNF-003, RNF-015
- **Reglas de negocio:** RN-003
- **Dependencias:** IMP-004
- **Entradas:** OpenAPI, mock fixtures, convenciones
- **Actividades:** Inicializar React/Vite/TS, Tailwind, shadcn/ui, Router, TanStack Query, React-PDF, Recharts; layout por rol, componentes de formulario, estados loading/error/empty, cliente API y validación Zod.
- **Componentes afectados:** frontend
- **Entregables:** Shell navegable, componentes y cliente REST tipado.
- **Pruebas:** T-IMP-006: Vitest/Testing Library: rutas, errores, teclado, build y responsive escritorio.
- **Criterios de aceptación:** CA-IMP-006: Build limpio; navegación y estado de error reproducibles con contrato mock marcado.
- **Definition of Done:** Frontend revisado; ningún mock se usa como integración real en release. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity
- **Paralelización:** 005,007 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Versiones React/PDF worker, cambios del esquema y CORS.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-007 — Compose y CI desde el primer incremento

- **ID:** IMP-007
- **Nombre:** Compose y CI desde el primer incremento
- **Fase / bloque:** PH-01-B04
- **Objetivo:** Obtener: Entorno local reproducible y pipeline temprano.
- **Alcance:** Preparar Dockerfiles/Compose base, volúmenes, puertos loopback, healthchecks y perfiles; CI lint, typecheck, tests y build; añadir pasos al integrarse servicios.
- **Fuera de alcance:** No requerir credenciales externas en PR ni publicar imágenes todavía.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-12
- **Requisitos relacionados:** No aplica directamente; RNF-009, RNF-014, RNF-017
- **Reglas de negocio:** No aplica directamente
- **Dependencias:** IMP-004
- **Entradas:** Estructura repo, comandos de test acordados
- **Actividades:** Preparar Dockerfiles/Compose base, volúmenes, puertos loopback, healthchecks y perfiles; CI lint, typecheck, tests y build; añadir pasos al integrarse servicios.
- **Componentes afectados:** infra, compose, .github/workflows
- **Entregables:** Entorno local reproducible y pipeline temprano.
- **Pruebas:** T-IMP-007: Validar compose config; levantar frontend/backend; ejecutar pipeline PR real.
- **Criterios de aceptación:** CA-IMP-007: Build automatizado verde y contenedores saludables; servicios incompletos identificados.
- **Definition of Done:** Evidencia CI y smoke local; integración completa se verifica en 033. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 005,006 (contratos de build) (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Puertos, RAM Docker, permisos y flakiness.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-008 — Autenticación y autorización de backend

- **ID:** IMP-008
- **Nombre:** Autenticación y autorización de backend
- **Fase / bloque:** PH-02-B01
- **Objetivo:** Obtener: API autenticada y pruebas de autorización.
- **Alcance:** Semillas de tres cuentas ficticias, Argon2id, JWT expiración, login/me/logout según ADR, dependencias RBAC y ownership; cuenta técnica separada para callbacks.
- **Fuera de alcance:** Sin registro público, SSO, recuperación externa.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01
- **Requisitos relacionados:** RF-001–RF-002; RNF-004–RNF-005, RNF-006, RNF-013
- **Reglas de negocio:** RN-003, RN-020
- **Dependencias:** IMP-005
- **Entradas:** Matriz de roles, modelo users
- **Actividades:** Semillas de tres cuentas ficticias, Argon2id, JWT expiración, login/me/logout según ADR, dependencias RBAC y ownership; cuenta técnica separada para callbacks.
- **Componentes afectados:** backend/identity
- **Entregables:** API autenticada y pruebas de autorización.
- **Pruebas:** T-IMP-008: Credenciales válidas/inválidas; expiración; 401/403/404; rol y ownership; logout conforme ADR.
- **Criterios de aceptación:** CA-IMP-008: Contraseñas no persistidas en claro; tokens vencidos y recursos ajenos rechazados.
- **Definition of Done:** Pruebas positivas y negativas; no exponer hash ni JWT en logs. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 009 con mocks,010 tras autenticación (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Robo JWT, acceso directo a IDs, roles manipulados.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-009 — Interfaz de autenticación y espacios por rol

- **ID:** IMP-009
- **Nombre:** Interfaz de autenticación y espacios por rol
- **Fase / bloque:** PH-02-B01
- **Objetivo:** Obtener: Pantallas de sesión y navegación autorizada.
- **Alcance:** Login/logout, sesión según ADR, manejo 401, navegación solicitante/evaluador/admin y perfil de lectura.
- **Fuera de alcance:** No gestionar usuarios desde esta unidad.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01
- **Requisitos relacionados:** RF-001–RF-002; RNF-003–RNF-004, RNF-015
- **Reglas de negocio:** RN-003
- **Dependencias:** IMP-006, IMP-008
- **Entradas:** API auth, rutas y matriz de permisos
- **Actividades:** Login/logout, sesión según ADR, manejo 401, navegación solicitante/evaluador/admin y perfil de lectura.
- **Componentes afectados:** frontend/features/identity
- **Entregables:** Pantallas de sesión y navegación autorizada.
- **Pruebas:** T-IMP-009: Vitest; E2E login por tres roles y sesión expirada.
- **Criterios de aceptación:** CA-IMP-009: Cada rol accede a sus pantallas; al salir no quedan datos de caché de otro usuario.
- **Definition of Done:** Verificado con API real local; UI no sustituye autorización backend. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity
- **Paralelización:** 010,011 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Persistencia de JWT y caché sensible.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-010 — Catálogo DF-01/DF-02 y expedientes en borrador

- **ID:** IMP-010
- **Nombre:** Catálogo DF-01/DF-02 y expedientes en borrador
- **Fase / bloque:** PH-02-B02
- **Objetivo:** Obtener: Endpoints catálogo, create/list/detail/update/history inicial.
- **Alcance:** Sembrar 2 tipos y 5 requisitos; código único, creación y consultas autorizadas; edición de borrador según contrato; asignación inicial determinista a evaluador activo; estado e historial.
- **Fuera de alcance:** No presentar ni procesar IA todavía; no CRUD de tipos dinámicos.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-02, MOD-03, MOD-10
- **Requisitos relacionados:** RF-003–RF-005, RF-027–RF-028; RNF-004, RNF-008, RNF-013
- **Reglas de negocio:** RN-001–RN-003, RN-020
- **Dependencias:** IMP-008
- **Entradas:** Modelo expedients, catálogo y reglas
- **Actividades:** Sembrar 2 tipos y 5 requisitos; código único, creación y consultas autorizadas; edición de borrador según contrato; asignación inicial determinista a evaluador activo; estado e historial.
- **Componentes afectados:** backend/procedures, expedients
- **Entregables:** Endpoints catálogo, create/list/detail/update/history inicial.
- **Pruebas:** T-IMP-010: Test dos trámites; unicidad; filtro por rol; borrador editable y restricciones.
- **Criterios de aceptación:** CA-IMP-010: Dos trámites y cinco requisitos disponibles; expedientes no se filtran a otros roles.
- **Definition of Done:** Migraciones, fixtures y contrato consistente. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 011,012 tras contrato (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Colisión de código, asignación ausente.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-011 — Custodia documental, versiones y acceso seguro

- **ID:** IMP-011
- **Nombre:** Custodia documental, versiones y acceso seguro
- **Fase / bloque:** PH-02-B03
- **Objetivo:** Obtener: API carga/consulta/contenido, metadatos y versionado.
- **Alcance:** Validar MIME real, límites 10 MB y 10 páginas, PDF legible no cifrado, PNG/JPG; Pillow; UUID/hash; guardar de forma atómica con limpieza de huérfanos; conservar versiones; original protegido.
- **Fuera de alcance:** No OCR local adicional, ni acceso público directo.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-04, MOD-10
- **Requisitos relacionados:** RF-006–RF-008; RNF-006, RNF-010, RNF-016
- **Reglas de negocio:** RN-004, RN-006, RN-020
- **Dependencias:** IMP-010
- **Entradas:** Contrato multipart, almacenamiento y ownership
- **Actividades:** Validar MIME real, límites 10 MB y 10 páginas, PDF legible no cifrado, PNG/JPG; Pillow; UUID/hash; guardar de forma atómica con limpieza de huérfanos; conservar versiones; original protegido.
- **Componentes afectados:** backend/documents, volumen
- **Entregables:** API carga/consulta/contenido, metadatos y versionado.
- **Pruebas:** T-IMP-011: Formato falso, corrupto, exceso bytes/páginas, descarga ajena, hash, sustitución sin sobrescritura.
- **Criterios de aceptación:** CA-IMP-011: Originales preservados y autorizados; archivo inválido no deja registros activos.
- **Definition of Done:** Pruebas y persistencia; política de carga y retención documentada. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 012 por mocks,013 tras custodia (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** PDF hostil, path traversal, inconsistencia archivo/DB.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-012 — Interfaz de ingreso de expedientes y documentos

- **ID:** IMP-012
- **Nombre:** Interfaz de ingreso de expedientes y documentos
- **Fase / bloque:** PH-02-B03
- **Objetivo:** Obtener: Flujo de borrador completo desde navegador.
- **Alcance:** Nueva solicitud DF-01/DF-02, formulario, checklist, guardar borrador, carga y vista PDF/imagen autenticada, mis expedientes y detalle.
- **Fuera de alcance:** No mostrar aprobación ni estado IA ficticio.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-02–MOD-04
- **Requisitos relacionados:** RF-003–RF-008, RF-027; RNF-003, RNF-015
- **Reglas de negocio:** RN-001–RN-006
- **Dependencias:** IMP-009, IMP-010, IMP-011
- **Entradas:** API catálogo/expedientes/docs
- **Actividades:** Nueva solicitud DF-01/DF-02, formulario, checklist, guardar borrador, carga y vista PDF/imagen autenticada, mis expedientes y detalle.
- **Componentes afectados:** frontend/features/intake
- **Entregables:** Flujo de borrador completo desde navegador.
- **Pruebas:** T-IMP-012: E2E crear ambos trámites, subir PDF/PNG, error de carga y abrir original.
- **Criterios de aceptación:** CA-IMP-012: Solicitante crea, guarda y recupera ambos tipos con archivos; errores visibles.
- **Definition of Done:** Integrado con backend real; accesibilidad y navegación comprobadas. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity
- **Paralelización:** 013,014 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Visor autenticado, límites de archivo y UX.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-013 — Presentación, trabajos IA persistentes y recuperación

- **ID:** IMP-013
- **Nombre:** Presentación, trabajos IA persistentes y recuperación
- **Fase / bloque:** PH-03-B01
- **Objetivo:** Obtener: Submit/process/status, worker interno de un proceso y recuperación.
- **Alcance:** Presentación con faltantes; snapshot de documentos; trabajo IA durable en SQLite; claim atómico, timeout, lease/recuperación, deduplicación por revisión; polling de progreso; error IA como estado de tarea separado y reintento autorizado.
- **Fuera de alcance:** No Celery, Redis, WebSockets ni aprobación automática.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-03, MOD-05, MOD-10
- **Requisitos relacionados:** RF-009–RF-011, RF-027–RF-028; RNF-003, RNF-010–RNF-011, RNF-013, RNF-018
- **Reglas de negocio:** RN-005, RN-007, RN-020
- **Dependencias:** IMP-010, IMP-011, IMP-005
- **Entradas:** Máquina de estados, contrato submit/process
- **Actividades:** Presentación con faltantes; snapshot de documentos; trabajo IA durable en SQLite; claim atómico, timeout, lease/recuperación, deduplicación por revisión; polling de progreso; error IA como estado de tarea separado y reintento autorizado.
- **Componentes afectados:** backend/workflow, extraction
- **Entregables:** Submit/process/status, worker interno de un proceso y recuperación.
- **Pruebas:** T-IMP-013: Presentar incompleto, doble submit/process, restart, job expirado y callback viejo; mock de extractor.
- **Criterios de aceptación:** CA-IMP-013: No se pierde expediente ni se duplica trabajo; fallo visible, reintento reproducible.
- **Definition of Done:** Estados públicos conservados, auditoría atómica, contrato y pruebas. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 014,017 por contrato (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Trabajo huérfano, transacción durante red, carreras.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-014 — Gemini, extracción híbrida y prompts versionados

- **ID:** IMP-014
- **Nombre:** Gemini, extracción híbrida y prompts versionados
- **Fase / bloque:** PH-03-B02
- **Objetivo:** Obtener: Adaptador IA, resultados por versión, prompts y evaluación inicial.
- **Alcance:** SDK google-genai, modelo configurable, PyMuPDF texto por página y detección de escaneo/contenido visual, multimodal, Pillow; clasificador zero-shot y cinco extractores few-shot con JSON/Pydantic, null/evidencia, versiones, timeout y errores 429; guardar modelo y uso.
- **Fuera de alcance:** Sin RAG, Function Calling conversacional, nuevos proveedores.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-05
- **Requisitos relacionados:** RF-009–RF-011; RNF-002, RNF-007, RNF-011, RNF-017
- **Reglas de negocio:** RN-007–RN-009
- **Dependencias:** IMP-013, IMP-003
- **Entradas:** Esquemas de los cinco documentos, API key validada, fixtures
- **Actividades:** SDK google-genai, modelo configurable, PyMuPDF texto por página y detección de escaneo/contenido visual, multimodal, Pillow; clasificador zero-shot y cinco extractores few-shot con JSON/Pydantic, null/evidencia, versiones, timeout y errores 429; guardar modelo y uso.
- **Componentes afectados:** backend/ai, extraction, prompts
- **Entregables:** Adaptador IA, resultados por versión, prompts y evaluación inicial.
- **Pruebas:** T-IMP-014: Mocks: JSON inválido, 429, ilegible, inyección; real: PDF digital, escaneado e imagen sintética; medir exactitud.
- **Criterios de aceptación:** CA-IMP-014: Cinco tipos soportados, esquema inválido nunca aceptado y desconocidos no fabricados; al menos un resultado real trazable.
- **Definition of Done:** Pruebas mock y smoke real diferenciados; revisión de cuotas y datos ficticios. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 015,016 con fixtures de contrato;017 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Alucinaciones, cuota, privacidad, licencia, límite de payload.
- **Estado inicial:** Pendiente; integración real bloqueada hasta preflight satisfactorio y dependencias

### IMP-015 — Motor determinista DF-01 — Reembolsos

- **ID:** IMP-015
- **Nombre:** Motor determinista DF-01 — Reembolsos
- **Fase / bloque:** PH-03-B03
- **Objetivo:** Obtener: Reglas RN-R01–R08 y resultado verificable.
- **Alcance:** Evaluar tres requisitos; Decimal PEN, tolerancia S/0.01, fechas, emisor, RUC formato, coincidencia pago y duplicidad por clave comercial normalizada; persistir regla, severidad, evidencia, revisión.
- **Fuera de alcance:** No consultar SUNAT, ni permitir excepciones no acordadas.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-06
- **Requisitos relacionados:** RF-012–RF-014; RNF-008, RNF-011
- **Reglas de negocio:** RN-011, RN-R01–RN-R08
- **Dependencias:** IMP-002, IMP-014
- **Entradas:** Esquema reembolso, campos normalizados y fixtures
- **Actividades:** Evaluar tres requisitos; Decimal PEN, tolerancia S/0.01, fechas, emisor, RUC formato, coincidencia pago y duplicidad por clave comercial normalizada; persistir regla, severidad, evidencia, revisión.
- **Componentes afectados:** backend/validation/reimbursements
- **Entregables:** Reglas RN-R01–R08 y resultado verificable.
- **Pruebas:** T-IMP-015: Parametrizar casos límite, ilegible, duplicado por mismo comprobante con distinto archivo, monedas y fechas.
- **Criterios de aceptación:** CA-IMP-015: Cada regla tiene prueba positiva/negativa; faltantes bloquean aprobación; alerta duplicada se trata según ADR.
- **Definition of Done:** Resultado reproducible sin IA y mapeo regla→test. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 016 si archivos separados (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Ambigüedad de importes, falsa detección de duplicidad.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-016 — Motor determinista DF-02 — Adquisiciones

- **ID:** IMP-016
- **Nombre:** Motor determinista DF-02 — Adquisiciones
- **Fase / bloque:** PH-03-B03
- **Objetivo:** Obtener: Reglas RN-C01–C07 y resultados.
- **Alcance:** Evaluar requisitos, vigencia, productos normalizados/cantidades, presupuesto, precios positivos, subtotales/totales, datos proveedor; persistir resultados y evidencias.
- **Fuera de alcance:** No selección autónoma de proveedor ni múltiples cotizaciones.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-06
- **Requisitos relacionados:** RF-012–RF-014; RNF-008, RNF-011
- **Reglas de negocio:** RN-011, RN-C01–RN-C07
- **Dependencias:** IMP-002, IMP-014
- **Entradas:** Esquema adquisición/cotización y fixtures
- **Actividades:** Evaluar requisitos, vigencia, productos normalizados/cantidades, presupuesto, precios positivos, subtotales/totales, datos proveedor; persistir resultados y evidencias.
- **Componentes afectados:** backend/validation/purchases
- **Entregables:** Reglas RN-C01–C07 y resultados.
- **Pruebas:** T-IMP-016: Vencimiento en fecha límite, partidas incompatibles, presupuesto, decimales y datos ausentes.
- **Criterios de aceptación:** CA-IMP-016: Todas las reglas verificadas con ejemplos; total excesivo no supera validación.
- **Definition of Done:** Pruebas y evidencia por regla; sin lógica duplicada de la UI. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 015 si revisión común coordinada (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Normalización de productos, impuestos y vigencia.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-017 — Orquestación de validaciones, observaciones y progreso

- **ID:** IMP-017
- **Nombre:** Orquestación de validaciones, observaciones y progreso
- **Fase / bloque:** PH-03-B04
- **Objetivo:** Obtener: Pipeline E2E, endpoints de progreso y validaciones.
- **Alcance:** Conectar extracción→validación→observaciones-generator.v1 con Prompt Chaining; usar explicación determinista si falla redacción, registrar ese hecho; guardar resultados por revisión y llevar a evaluación solo si procesamiento terminado; exponer resultados y estado.
- **Fuera de alcance:** No aprobación por IA, ni ocultar errores del proveedor.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-05–MOD-06, MOD-10
- **Requisitos relacionados:** RF-012–RF-016, RF-027–RF-028; RNF-003, RNF-011–RNF-013, RNF-018
- **Reglas de negocio:** RN-007–RN-009, RN-011, RN-020
- **Dependencias:** IMP-013, IMP-014, IMP-015, IMP-016
- **Entradas:** Resultados de extracción, reglas y estados
- **Actividades:** Conectar extracción→validación→observaciones-generator.v1 con Prompt Chaining; usar explicación determinista si falla redacción, registrar ese hecho; guardar resultados por revisión y llevar a evaluación solo si procesamiento terminado; exponer resultados y estado.
- **Componentes afectados:** backend/extraction, validation, workflow
- **Entregables:** Pipeline E2E, endpoints de progreso y validaciones.
- **Pruebas:** T-IMP-017: Integración ambos trámites; IA inválida, faltantes, error de explicación, job antiguo; trazabilidad.
- **Criterios de aceptación:** CA-IMP-017: Salida estructurada y observaciones corresponden a reglas, nunca cambian veredicto; estado actualizado correctamente.
- **Definition of Done:** Gemini real verificado y tests deterministas verdes. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 018 UI con contrato (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Datos obsoletos, observaciones inventadas, reintento.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-018 — Centro de revisión documental — interfaz de análisis

- **ID:** IMP-018
- **Nombre:** Centro de revisión documental — interfaz de análisis
- **Fase / bloque:** PH-03-B04
- **Objetivo:** Obtener: Centro de revisión y estados visibles.
- **Alcance:** Mostrar original y campos extraídos, documentos faltantes, evidencia y observaciones, progreso y reintento autorizado; bandeja evaluador asignado.
- **Fuera de alcance:** No emitir decisiones ni sobrescribir campos todavía.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-04–MOD-07
- **Requisitos relacionados:** RF-008, RF-015–RF-016, RF-027; RNF-003, RNF-015
- **Reglas de negocio:** RN-009–RN-011
- **Dependencias:** IMP-012, IMP-017
- **Entradas:** API resultado, validaciones, polling
- **Actividades:** Mostrar original y campos extraídos, documentos faltantes, evidencia y observaciones, progreso y reintento autorizado; bandeja evaluador asignado.
- **Componentes afectados:** frontend/features/review
- **Entregables:** Centro de revisión y estados visibles.
- **Pruebas:** T-IMP-018: E2E expediente procesado, faltante, ilegible, fallo de IA, estado de tarea.
- **Criterios de aceptación:** CA-IMP-018: Evaluador puede inspeccionar originales y resultados por revisión; faltantes claramente visibles.
- **Definition of Done:** Verificado con ambos trámites reales y fixtures negativos. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity
- **Paralelización:** 019,020 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Carga de PDF, caché de revisiones, confusión de estados.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-019 — Corrección humana, decisión y subsanación en backend

- **ID:** IMP-019
- **Nombre:** Corrección humana, decisión y subsanación en backend
- **Fase / bloque:** PH-04-B01
- **Objetivo:** Obtener: API PATCH extraction/review, resubmit y eventos de negocio.
- **Alcance:** Correcciones versionadas, revalidación, control de versión para concurrencia, motivo obligatorio de observación/rechazo; aprobación solo con reglas obligatorias satisfechas; snapshot y eventos persistidos atómicamente; subsanación conserva versiones y obliga reprocesar.
- **Fuera de alcance:** No ejecutar UiPath ni enviar SMTP en la transacción.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-03–MOD-04, MOD-06–MOD-07, MOD-10
- **Requisitos relacionados:** RF-017–RF-019, RF-027–RF-028; RNF-004, RNF-011, RNF-013, RNF-018
- **Reglas de negocio:** RN-006, RN-010–RN-015, RN-020
- **Dependencias:** IMP-017, IMP-008
- **Entradas:** Matriz de transiciones y contratos review/correction
- **Actividades:** Correcciones versionadas, revalidación, control de versión para concurrencia, motivo obligatorio de observación/rechazo; aprobación solo con reglas obligatorias satisfechas; snapshot y eventos persistidos atómicamente; subsanación conserva versiones y obliga reprocesar.
- **Componentes afectados:** backend/reviews, workflow, audit
- **Entregables:** API PATCH extraction/review, resubmit y eventos de negocio.
- **Pruebas:** T-IMP-019: Corrección, bloqueo aprobación, doble review, rechazo, subsanación/revisión vieja, permisos.
- **Criterios de aceptación:** CA-IMP-019: Ninguna decisión automática; toda acción crítica con actor y fecha; aprobaciones/observaciones generan eventos únicos.
- **Definition of Done:** Transiciones y auditoría verificadas por Pytest; eventos listos para consumidores. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 020,021,022,024 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Aprobación TOCTOU, pérdida de historial, eventos duplicados.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-020 — Interfaz de decisión, subsanación e historial

- **ID:** IMP-020
- **Nombre:** Interfaz de decisión, subsanación e historial
- **Fase / bloque:** PH-04-B02
- **Objetivo:** Obtener: Flujo de revisión humana completo.
- **Alcance:** Editar campos con motivo, mostrar nueva validación, botones autorizados, observar/rechazar con motivo, subsanar versión de archivo y reenviar, historial visible.
- **Fuera de alcance:** No reintentar RPA ni gestionar usuarios aún.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-03, MOD-04, MOD-07, MOD-10
- **Requisitos relacionados:** RF-017–RF-019, RF-027–RF-028; RNF-003, RNF-015
- **Reglas de negocio:** RN-006, RN-010–RN-014, RN-020
- **Dependencias:** IMP-018, IMP-019
- **Entradas:** API review y correction
- **Actividades:** Editar campos con motivo, mostrar nueva validación, botones autorizados, observar/rechazar con motivo, subsanar versión de archivo y reenviar, historial visible.
- **Componentes afectados:** frontend/features/review, intake
- **Entregables:** Flujo de revisión humana completo.
- **Pruebas:** T-IMP-020: E2E validación bloqueante, corrección, observar, subsanar, aprobar y rechazar.
- **Criterios de aceptación:** CA-IMP-020: Dos roles completan ciclo correcto; backend rechaza aprobación directa indebida.
- **Definition of Done:** Pruebas y demo GATE-04; ninguna acción cambia estado local sin confirmación servidor. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity
- **Paralelización:** 021,022,024 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** UI obsoleta y estados inconsistentes.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-021 — Portal legacy independiente

- **ID:** IMP-021
- **Nombre:** Portal legacy independiente
- **Fase / bloque:** PH-05-B01
- **Objetivo:** Obtener: Portal funcional, DB/volumen independiente, guía de selectores.
- **Alcance:** Construir portal pequeño con formulario clásico y búsqueda/listado, almacenamiento propio, unicidad por código expediente y confirmación recuperable; selectores estables y registro de ambos trámites.
- **Fuera de alcance:** No API pública de integración ni acceso a BD DocuFlow; sin ERP real.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-08
- **Requisitos relacionados:** RF-021–RF-022; RNF-009–RNF-010
- **Reglas de negocio:** RN-016, RN-018
- **Dependencias:** IMP-007, IMP-002
- **Entradas:** Contrato de payload legacy y puerto 8081
- **Actividades:** Construir portal pequeño con formulario clásico y búsqueda/listado, almacenamiento propio, unicidad por código expediente y confirmación recuperable; selectores estables y registro de ambos trámites.
- **Componentes afectados:** integrations/legacy, compose (PR coordinado)
- **Entregables:** Portal funcional, DB/volumen independiente, guía de selectores.
- **Pruebas:** T-IMP-021: E2E formulario manual, duplicado, recuperación código, reinicio portal.
- **Criterios de aceptación:** CA-IMP-021: Solo interfaz del portal registra; el mismo expediente no se duplica.
- **Definition of Done:** Evidencia real de portal; selectores y campos congelados. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity
- **Paralelización:** 013–020,022 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Cambios de DOM, duplicación al perder respuesta.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-022 — Cola RPA, claim, resultado y reintento

- **ID:** IMP-022
- **Nombre:** Cola RPA, claim, resultado y reintento
- **Fase / bloque:** PH-05-B02
- **Objetivo:** Obtener: API claim/result/retry y estado persistente.
- **Alcance:** Consumir aprobación única, snapshot de payload, claim atómico, lease y attempt ID, validación de callback, transición aprobado→pendiente→en proceso→registrado/error; reintento admin, códigos únicos; reconciliar tras fallo ambiguo.
- **Fuera de alcance:** No escribir en portal ni simular confirmaciones en modo real.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-08, MOD-10
- **Requisitos relacionados:** RF-020–RF-023, RF-027–RF-028; RNF-004, RNF-010–RNF-011, RNF-013, RNF-018
- **Reglas de negocio:** RN-015–RN-018, RN-020
- **Dependencias:** IMP-019
- **Entradas:** Eventos aprobación, contrato de tarea y credencial técnica
- **Actividades:** Consumir aprobación única, snapshot de payload, claim atómico, lease y attempt ID, validación de callback, transición aprobado→pendiente→en proceso→registrado/error; reintento admin, códigos únicos; reconciliar tras fallo ambiguo.
- **Componentes afectados:** backend/automation/rpa
- **Entregables:** API claim/result/retry y estado persistente.
- **Pruebas:** T-IMP-022: Aprobado único, no aprobado, concurrencia, replay, timeout, callback tardío y duplicado.
- **Criterios de aceptación:** CA-IMP-022: Solo tarea aprobada; confirmación válida necesaria para registrado; fallo conserva aprobación.
- **Definition of Done:** Contrato probado; mock no sustituye ejecución UiPath. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 021,024 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Tarea perdida, falsificación callback, doble registro.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-023 — UiPath Attended Robot y reconciliación real

- **ID:** IMP-023
- **Nombre:** UiPath Attended Robot y reconciliación real
- **Fase / bloque:** PH-05-B02
- **Objetivo:** Obtener: Proyecto UiPath, guía y evidencia de ejecución real.
- **Alcance:** Construir workflow Studio, claim autenticado, abrir navegador, consultar por código antes de registrar, llenar y enviar formulario, leer confirmación, devolver resultado; manejar fallo y timeout; ejecutar manualmente.
- **Fuera de alcance:** No Orchestrator, automatización desatendida ni acceso API del portal.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-08
- **Requisitos relacionados:** RF-021–RF-023; RNF-011, RNF-017–RNF-018
- **Reglas de negocio:** RN-015–RN-018
- **Dependencias:** IMP-021, IMP-022, IMP-003
- **Entradas:** Windows, robot habilitado, selectores y API
- **Actividades:** Construir workflow Studio, claim autenticado, abrir navegador, consultar por código antes de registrar, llenar y enviar formulario, leer confirmación, devolver resultado; manejar fallo y timeout; ejecutar manualmente.
- **Componentes afectados:** integrations/uipath, host Windows
- **Entregables:** Proyecto UiPath, guía y evidencia de ejecución real.
- **Pruebas:** T-IMP-023: Ejecutar DF-01 y DF-02; reintento tras pérdida de callback, fallo de navegador, duplicado.
- **Criterios de aceptación:** CA-IMP-023: Robot real registra ambos tipos por UI; repetición recupera código sin nuevo registro.
- **Definition of Done:** Captura del portal y callback correlacionados; prueba humana firmada. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Humano + Codex (contratos)
- **Paralelización:** 024,025,026 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Licencia/extension, ventana activa, selectores y error ambiguo.
- **Estado inicial:** Pendiente; integración real bloqueada hasta preflight satisfactorio y dependencias

### IMP-024 — Despacho durable de notificaciones

- **ID:** IMP-024
- **Nombre:** Despacho durable de notificaciones
- **Fase / bloque:** PH-05-B03
- **Objetivo:** Obtener: Outbox/dispatcher y API de resultados.
- **Alcance:** Crear notificaciones con clave única por evento, destinatario autorizado, estado/intentos; dispatcher persistente, webhook autenticado, timeout, callback y reconciliación de resultado incierto; no revertir expediente.
- **Fuera de alcance:** No enviar SMTP desde backend ni reintentar envíos inciertos ciegamente.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-09, MOD-10
- **Requisitos relacionados:** RF-024–RF-026, RF-028; RNF-010–RNF-011, RNF-013, RNF-017–RNF-018
- **Reglas de negocio:** RN-019–RN-020
- **Dependencias:** IMP-019, IMP-022
- **Entradas:** Eventos observación/rechazo/registro y contrato webhook
- **Actividades:** Crear notificaciones con clave única por evento, destinatario autorizado, estado/intentos; dispatcher persistente, webhook autenticado, timeout, callback y reconciliación de resultado incierto; no revertir expediente.
- **Componentes afectados:** backend/automation/notifications
- **Entregables:** Outbox/dispatcher y API de resultados.
- **Pruebas:** T-IMP-024: Mock de n8n caído, duplicado, callback repetido/falso, reinicio y resultado desconocido.
- **Criterios de aceptación:** CA-IMP-024: Notificación independiente; evento único; fallos visibles; recuperación controlada.
- **Definition of Done:** Pruebas y estado auditable; callback autenticado. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 021,023,025 con contrato (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** SMTP no ofrece exactamente una vez, pérdida de respuesta.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-025 — n8n y notificaciones SMTP reales

- **ID:** IMP-025
- **Nombre:** n8n y notificaciones SMTP reales
- **Fase / bloque:** PH-05-B03
- **Objetivo:** Obtener: Tres workflows y evidencia SMTP real.
- **Alcance:** Crear WF-01/02/03 exportables: observar, rechazar y registro confirmado; plantillas mínimas, credenciales en n8n, callback resultado, control idempotencia y error; activar URL de producción local.
- **Fuera de alcance:** No adjuntar originales ni utilizar direcciones de terceros no autorizadas.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-09
- **Requisitos relacionados:** RF-024–RF-026; RNF-007, RNF-011, RNF-017–RNF-018
- **Reglas de negocio:** RN-019
- **Dependencias:** IMP-024, IMP-003
- **Entradas:** Webhook/resultado, SMTP autorizado y n8n
- **Actividades:** Crear WF-01/02/03 exportables: observar, rechazar y registro confirmado; plantillas mínimas, credenciales en n8n, callback resultado, control idempotencia y error; activar URL de producción local.
- **Componentes afectados:** integrations/n8n, config local
- **Entregables:** Tres workflows y evidencia SMTP real.
- **Pruebas:** T-IMP-025: Cada evento ejecuta workflow; destinatario autorizado; SMTP error; reenvío controlado; callback.
- **Criterios de aceptación:** CA-IMP-025: Envío real aceptado por SMTP para cada evento; error registrado y estado administrativo intacto.
- **Definition of Done:** JSON sin credenciales, importación reproducible, evidencia real diferenciada de mock. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Humano + Codex
- **Paralelización:** 023,026 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** TLS, contraseñas de aplicación, cuota y duplicados.
- **Estado inicial:** Pendiente; integración real bloqueada hasta preflight satisfactorio y dependencias

### IMP-026 — Centro de automatización y notificaciones en interfaz

- **ID:** IMP-026
- **Nombre:** Centro de automatización y notificaciones en interfaz
- **Fase / bloque:** PH-05-B04
- **Objetivo:** Obtener: Pantallas de seguimiento y gestión RPA.
- **Alcance:** Mostrar registro pendiente/en proceso/registrado/error, código externo, estado correo separado, reintento autorizado admin e historial para solicitante.
- **Fuera de alcance:** No prometer ejecución desatendida ni modificar estado directamente.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-08–MOD-10
- **Requisitos relacionados:** RF-022–RF-023, RF-026–RF-028; RNF-003, RNF-015
- **Reglas de negocio:** RN-017–RN-020
- **Dependencias:** IMP-020, IMP-022, IMP-024
- **Entradas:** API estados RPA/SMTP, retry e historial
- **Actividades:** Mostrar registro pendiente/en proceso/registrado/error, código externo, estado correo separado, reintento autorizado admin e historial para solicitante.
- **Componentes afectados:** frontend/features/automation, notifications
- **Entregables:** Pantallas de seguimiento y gestión RPA.
- **Pruebas:** T-IMP-026: E2E con mock y real local: pendiente, error, retry, código, error correo.
- **Criterios de aceptación:** CA-IMP-026: Aprobado y registrado se distinguen; solo admin reintenta; correo no revierte estado.
- **Definition of Done:** Integración verificada y guía para operador UiPath. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity
- **Paralelización:** 023,025 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Interpretación de estado y reintentos inseguros.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-027 — Administración de usuarios y asignaciones

- **ID:** IMP-027
- **Nombre:** Administración de usuarios y asignaciones
- **Fase / bloque:** PH-06-B01
- **Objetivo:** Obtener: Administración mínima y filtros de expediente.
- **Alcance:** API y pantalla admin: listar, crear/activar/desactivar usuarios, asignar evaluador a expediente según ADR; impedir escalada y desactivar último admin; búsqueda/paginación.
- **Fuera de alcance:** Sin registro público ni editor de permisos arbitrarios.
- **Prioridad:** P1
- **Módulos relacionados:** MOD-01, MOD-03, MOD-10
- **Requisitos relacionados:** RF-002, RF-030, RF-033; RNF-004–RNF-005, RNF-013
- **Reglas de negocio:** RN-003, RN-020
- **Dependencias:** IMP-008, IMP-010
- **Entradas:** Matriz RBAC y contratos admin
- **Actividades:** API y pantalla admin: listar, crear/activar/desactivar usuarios, asignar evaluador a expediente según ADR; impedir escalada y desactivar último admin; búsqueda/paginación.
- **Componentes afectados:** backend/identity, frontend/features/admin
- **Entregables:** Administración mínima y filtros de expediente.
- **Pruebas:** T-IMP-027: Pruebas acceso no admin, asignación a inactivo, búsqueda y cambio auditado.
- **Criterios de aceptación:** CA-IMP-027: Admin gestiona usuarios/asignación; evaluador solo expedientes asignados.
- **Definition of Done:** PR backend primero o contrato mock; E2E integrado. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex + Antigravity (subtareas separadas)
- **Paralelización:** 021–026 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Escalada de privilegios, reasignación durante revisión.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-028 — Dashboard de negocio y filtros

- **ID:** IMP-028
- **Nombre:** Dashboard de negocio y filtros
- **Fase / bloque:** PH-06-B01
- **Objetivo:** Obtener: Dashboard y consulta real por rol.
- **Alcance:** API agregada por estado y periodo, recuentos reales y filtros/búsqueda/paginación; React/Recharts, tablas, estados vacíos, filtros por rol; separar estados administrativos y automatizaciones.
- **Fuera de alcance:** No inventar valores ni usar Grafana como UI de usuario.
- **Prioridad:** P1
- **Módulos relacionados:** MOD-03, MOD-10, MOD-11
- **Requisitos relacionados:** RF-029–RF-030; RNF-003, RNF-013, RNF-015
- **Reglas de negocio:** RN-003, RN-020
- **Dependencias:** IMP-019, IMP-022, IMP-024, IMP-027
- **Entradas:** Contratos summary/list, datos persistentes
- **Actividades:** API agregada por estado y periodo, recuentos reales y filtros/búsqueda/paginación; React/Recharts, tablas, estados vacíos, filtros por rol; separar estados administrativos y automatizaciones.
- **Componentes afectados:** backend/reporting, frontend/features/dashboard
- **Entregables:** Dashboard y consulta real por rol.
- **Pruebas:** T-IMP-028: Contrastar agregados SQL con fixtures; sin datos, filtros, propiedad, reinicio.
- **Criterios de aceptación:** CA-IMP-028: Indicadores coinciden con BD y no exponen expedientes ajenos.
- **Definition of Done:** Pruebas UI/backend y capturas con datos reales de prueba. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex + Antigravity (subtareas separadas)
- **Paralelización:** 029,030 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Métricas inconsistentes, doble conteo y datos sensibles.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-029 — Instrumentación Prometheus y reconciliación de métricas

- **ID:** IMP-029
- **Nombre:** Instrumentación Prometheus y reconciliación de métricas
- **Fase / bloque:** PH-06-B02
- **Objetivo:** Obtener: Métricas, reglas de scrape y documentación.
- **Alcance:** Instrumentar HTTP y latencia, resultados IA/tokens, validaciones, RPA/SMTP; histograms y counters; gauges desde BD, etiquetas de cardinalidad baja; /metrics interno; scrape n8n si disponible.
- **Fuera de alcance:** No etiquetas por ID/email ni monitorizar contenido documental.
- **Prioridad:** P1
- **Módulos relacionados:** MOD-05, MOD-08–MOD-12
- **Requisitos relacionados:** RF-031; RNF-012–RNF-013
- **Reglas de negocio:** RN-020
- **Dependencias:** IMP-005, IMP-017, IMP-022, IMP-024
- **Entradas:** Catálogo de eventos, hooks y estados persistentes
- **Actividades:** Instrumentar HTTP y latencia, resultados IA/tokens, validaciones, RPA/SMTP; histograms y counters; gauges desde BD, etiquetas de cardinalidad baja; /metrics interno; scrape n8n si disponible.
- **Componentes afectados:** backend/observability, monitoring/prometheus
- **Entregables:** Métricas, reglas de scrape y documentación.
- **Pruebas:** T-IMP-029: Pruebas de nombres, incrementos, errores, reinicio y ausencia de PII.
- **Criterios de aceptación:** CA-IMP-029: Prometheus scrape real activo; métricas cambian tras operaciones y gauges se reconcilian.
- **Definition of Done:** Evidencia targets UP y consulta real; exposición restringida. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 028,030 con contrato de métricas (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Contadores tras reinicio, cardinalidad, métricas inexistentes.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-030 — Grafana y dashboards aprovisionados

- **ID:** IMP-030
- **Nombre:** Grafana y dashboards aprovisionados
- **Fase / bloque:** PH-06-B02
- **Objetivo:** Obtener: JSON dashboards, provisioning y capturas.
- **Alcance:** Aprovisionar datasource y 3 dashboards: Infrastructure & API, AI & Document Processing, Business & Automation; paneles sin datos honestos, alertas mínimas; cAdvisor solo opcional.
- **Fuera de alcance:** No Loki/Tempo ni panel CPU/RAM si no hay fuente válida.
- **Prioridad:** P1
- **Módulos relacionados:** MOD-12
- **Requisitos relacionados:** RF-032; RNF-012
- **Reglas de negocio:** RN-020
- **Dependencias:** IMP-029, IMP-007
- **Entradas:** Métricas y queries PromQL
- **Actividades:** Aprovisionar datasource y 3 dashboards: Infrastructure & API, AI & Document Processing, Business & Automation; paneles sin datos honestos, alertas mínimas; cAdvisor solo opcional.
- **Componentes afectados:** monitoring/grafana, compose
- **Entregables:** JSON dashboards, provisioning y capturas.
- **Pruebas:** T-IMP-030: PromQL con series reales, reinicio y visualización tras operaciones.
- **Criterios de aceptación:** CA-IMP-030: Tres dashboards accesibles y poblados por métricas reales cuando hay actividad.
- **Definition of Done:** Configuración versionada; ninguna métrica inventada. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex
- **Paralelización:** 028,031 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Queries inválidas, contenedores Desktop y puertos.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-031 — Hardening y recuperación del sistema

- **ID:** IMP-031
- **Nombre:** Hardening y recuperación del sistema
- **Fase / bloque:** PH-07-B01
- **Objetivo:** Obtener: Checklist de hardening, escaneos y recuperación probada.
- **Alcance:** Revisar CORS, credenciales, auth webhooks, descargas y logs, protección documental, límites, aislamiento, backups locales, restore y lease recovery; Trivy y Dependabot, fijación versiones y revisión de licencia.
- **Fuera de alcance:** No infra cloud ni controles empresariales ajenos al MVP.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-12
- **Requisitos relacionados:** RF-002, RF-007, RF-019, RF-023, RF-026, RF-028; RNF-004–RNF-007, RNF-009–RNF-011, RNF-013, RNF-016–RNF-018
- **Reglas de negocio:** RN-003–RN-004, RN-006, RN-010–RN-020
- **Dependencias:** IMP-020, IMP-023, IMP-025, IMP-026, IMP-027, IMP-029
- **Entradas:** Flujo real integrado, ADR seguridad y datos
- **Actividades:** Revisar CORS, credenciales, auth webhooks, descargas y logs, protección documental, límites, aislamiento, backups locales, restore y lease recovery; Trivy y Dependabot, fijación versiones y revisión de licencia.
- **Componentes afectados:** backend, infra, security, docs
- **Entregables:** Checklist de hardening, escaneos y recuperación probada.
- **Pruebas:** T-IMP-031: Ataques de acceso cruzado, archivo hostil sintético, prompt injection, callback falso, reinicio durante tareas, restore.
- **Criterios de aceptación:** CA-IMP-031: Sin vulnerabilidades críticas sin tratamiento; no pérdida de expediente/archivo; secretos no versionados.
- **Definition of Done:** Riesgos residuales aprobados; pruebas y evidencia guardadas. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex + humano
- **Paralelización:** 030,032 (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Exposición puertos, pérdida de datos, secretos y licencias.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-032 — Suite integral E2E y matriz de pruebas

- **ID:** IMP-032
- **Nombre:** Suite integral E2E y matriz de pruebas
- **Fase / bloque:** PH-07-B02
- **Objetivo:** Obtener: Reporte trazable de resultados, incidencias y evidencias.
- **Alcance:** Ejecutar suite Playwright, Pytest, Vitest, contrato y escenarios reales, incluyendo ambos trámites, subsanación y fallos; separar perfil CI simulado de smoke real.
- **Fuera de alcance:** No declarar mocks como prueba de servicio externo.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-12
- **Requisitos relacionados:** RF-001–RF-033; RNF-003–RNF-018
- **Reglas de negocio:** RN-001–RN-020, RN-R01–RN-R08, RN-C01–RN-C07
- **Dependencias:** IMP-020, IMP-023, IMP-025, IMP-026, IMP-027, IMP-028, IMP-030, IMP-031
- **Entradas:** Fixtures con verdad de referencia, entorno integrado
- **Actividades:** Ejecutar suite Playwright, Pytest, Vitest, contrato y escenarios reales, incluyendo ambos trámites, subsanación y fallos; separar perfil CI simulado de smoke real.
- **Componentes afectados:** tests/e2e, fixtures, docs/evidence
- **Entregables:** Reporte trazable de resultados, incidencias y evidencias.
- **Pruebas:** T-IMP-032: Todos los casos TC-01–TC-24 y T-IMP aplicables; browser moderno; pruebas de estado y autorización.
- **Criterios de aceptación:** CA-IMP-032: Cada RF P0/P1 tiene evidencia; ninguna prueba crítica falla; integraciones reales demostradas.
- **Definition of Done:** Gate bloqueado ante defectos críticos; fallos no ocultados. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Antigravity + Codex + humano
- **Paralelización:** 033 tras pruebas (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Flaky tests, credenciales, falta de datos de referencia.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-033 — Despliegue reproducible, CI/CD y GHCR

- **ID:** IMP-033
- **Nombre:** Despliegue reproducible, CI/CD y GHCR
- **Fase / bloque:** PH-07-B03
- **Objetivo:** Obtener: Pipeline real verde, imágenes y runbook local.
- **Alcance:** Cerrar imágenes frontend/backend/legacy, tags por SHA, CI pruebas y build, Trivy; publicar GHCR privado cuando permisos habilitados; levantar desde clon limpio, importar workflows y aprovisionar dashboards.
- **Fuera de alcance:** No exponer puertos públicos ni deploy remoto.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-12
- **Requisitos relacionados:** No aplica directamente; RNF-009–RNF-010, RNF-014, RNF-017–RNF-018
- **Reglas de negocio:** RN-020
- **Dependencias:** IMP-007, IMP-031, IMP-032
- **Entradas:** Compose completo, pruebas y permisos paquetes
- **Actividades:** Cerrar imágenes frontend/backend/legacy, tags por SHA, CI pruebas y build, Trivy; publicar GHCR privado cuando permisos habilitados; levantar desde clon limpio, importar workflows y aprovisionar dashboards.
- **Componentes afectados:** compose, Dockerfiles, .github
- **Entregables:** Pipeline real verde, imágenes y runbook local.
- **Pruebas:** T-IMP-033: CI en PR/main, pull y arranque limpio, reinicio con volúmenes, smoke health.
- **Criterios de aceptación:** CA-IMP-033: Compose reproducible y pruebas automatizadas funcionales; GHCR comprobado o desviación aprobada sin falsear publicación.
- **Definition of Done:** Versiones fijadas, logs/evidencias; sin secretos en imagen. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Codex + humano
- **Paralelización:** 034 con entorno estable (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Permisos GHCR, volumen faltante, configuración manual n8n.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-034 — Evaluación experimental de indicadores

- **ID:** IMP-034
- **Nombre:** Evaluación experimental de indicadores
- **Fase / bloque:** PH-08-B01
- **Objetivo:** Obtener: Dataset, registros crudos y tabla objetivo/real/limitación.
- **Alcance:** Medir tiempos manual/asistido, exactitud, faltantes, RPA, SMTP, auditoría, p95 API y mediana IA; registrar muestras, fallos y configuración; comparar con metas.
- **Fuera de alcance:** No fabricar resultados ni excluir errores para alcanzar metas.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-05–MOD-12
- **Requisitos relacionados:** RF-009–RF-015, RF-020–RF-028, RF-031–RF-032; RNF-001–RNF-002, RNF-007, RNF-012–RNF-014
- **Reglas de negocio:** RN-007–RN-009, RN-015–RN-020
- **Dependencias:** IMP-032, IMP-033
- **Entradas:** 20 expedientes sintéticos, ground truth y mediciones
- **Actividades:** Medir tiempos manual/asistido, exactitud, faltantes, RPA, SMTP, auditoría, p95 API y mediana IA; registrar muestras, fallos y configuración; comparar con metas.
- **Componentes afectados:** fixtures, docs/evidence, docs/results
- **Entregables:** Dataset, registros crudos y tabla objetivo/real/limitación.
- **Pruebas:** T-IMP-034: Recalcular indicadores desde evidencia; verificar denominadores, n y escenarios.
- **Criterios de aceptación:** CA-IMP-034: Ocho indicadores medidos o no evaluables justificados; metas incumplidas reportadas.
- **Definition of Done:** Resultados reproducibles y revisados; desviaciones críticas bloquean aceptación según D11. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Humano + Codex
- **Paralelización:** 035 en paralelo documental (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Muestra pequeña, sesgo, cuota y latencia variable.
- **Estado inicial:** Pendiente; dependencias no verificadas

### IMP-035 — Liberación MVP, documentación y demostración

- **ID:** IMP-035
- **Nombre:** Liberación MVP, documentación y demostración
- **Fase / bloque:** PH-08-B02
- **Objetivo:** Obtener: Release verificable y paquete de evidencias.
- **Alcance:** Actualizar README y runbooks, arquitectura as-built, trazabilidad, changelog, preparar guion de demo de 2 trámites, observación/subsanación, RPA/SMTP y Grafana; ensayo; tag v1.0.0 solo al pasar aceptación.
- **Fuera de alcance:** No implementar MOD-13/14 ni declarar nota garantizada.
- **Prioridad:** P0
- **Módulos relacionados:** MOD-01–MOD-12
- **Requisitos relacionados:** RF-001–RF-033; RNF-001–RNF-018
- **Reglas de negocio:** RN-001–RN-020, RN-R01–RN-R08, RN-C01–RN-C07
- **Dependencias:** IMP-033, IMP-034
- **Entradas:** Gates anteriores, resultados y rúbrica
- **Actividades:** Actualizar README y runbooks, arquitectura as-built, trazabilidad, changelog, preparar guion de demo de 2 trámites, observación/subsanación, RPA/SMTP y Grafana; ensayo; tag v1.0.0 solo al pasar aceptación.
- **Componentes afectados:** docs, repo, entrega académica
- **Entregables:** Release verificable y paquete de evidencias.
- **Pruebas:** T-IMP-035: Ensayo desde clon limpio, revisión matriz y checklist final, aceptación equipo.
- **Criterios de aceptación:** CA-IMP-035: GATE-08 aprobado, alcance P0/P1 completo, ningún bloqueo crítico; evidencia de integraciones reales.
- **Definition of Done:** Tag y commit identificables, estado final y riesgos residuales documentados. Registrar SHA/PR, resultados y handoff conforme §14; sin defectos críticos abiertos.
- **Agente recomendado:** Humano + Codex + Antigravity
- **Paralelización:** Ninguna liberación anterior a gate (solo con dependencias o mock de contrato aprobado).
- **Riesgos:** Fallo de demo, divergencia documentación/código y plazos.
- **Estado inicial:** Pendiente; dependencias no verificadas


## 9. Grafo de dependencias

Grafo completo de unidades (sin ciclos; el orden numérico es topológico). Las aristas representan dependencias de implementación/aceptación y no impiden preparar mocks de contrato.

```mermaid
flowchart TD
 subgraph PH00["PH-00 Project Definition"]
  I001["IMP-001 Consolidación del alcance y ADR bloqueantes"]
  I002["IMP-002 Contratos de dominio, datos e integración"]
  I003["IMP-003 Preflight de entorno y credenciales"]
 end
 subgraph PH01["PH-01 Engineering Foundation"]
  I004["IMP-004 Repositorio, estándares y contexto persistente"]
  I005["IMP-005 Fundamentos FastAPI, persistencia y auditoría"]
  I006["IMP-006 Fundamentos frontend y Design System"]
  I007["IMP-007 Compose y CI desde el primer incremento"]
 end
 subgraph PH02["PH-02 Identity & Document Intake"]
  I008["IMP-008 Autenticación y autorización de backend"]
  I009["IMP-009 Interfaz de autenticación y espacios por rol"]
  I010["IMP-010 Catálogo DF-01/DF-02 y expedientes en borrador"]
  I011["IMP-011 Custodia documental, versiones y acceso seguro"]
  I012["IMP-012 Interfaz de ingreso de expedientes y documentos"]
 end
 subgraph PH03["PH-03 Intelligent Document Processing"]
  I013["IMP-013 Presentación, trabajos IA persistentes y recuperación"]
  I014["IMP-014 Gemini, extracción híbrida y prompts versionados"]
  I015["IMP-015 Motor determinista DF-01 — Reembolsos"]
  I016["IMP-016 Motor determinista DF-02 — Adquisiciones"]
  I017["IMP-017 Orquestación de validaciones, observaciones y progreso"]
  I018["IMP-018 Centro de revisión documental — interfaz de análisis"]
 end
 subgraph PH04["PH-04 Human Review & Workflow"]
  I019["IMP-019 Corrección humana, decisión y subsanación en backend"]
  I020["IMP-020 Interfaz de decisión, subsanación e historial"]
 end
 subgraph PH05["PH-05 Business Automation"]
  I021["IMP-021 Portal legacy independiente"]
  I022["IMP-022 Cola RPA, claim, resultado y reintento"]
  I023["IMP-023 UiPath Attended Robot y reconciliación real"]
  I024["IMP-024 Despacho durable de notificaciones"]
  I025["IMP-025 n8n y notificaciones SMTP reales"]
  I026["IMP-026 Centro de automatización y notificaciones en interfaz"]
 end
 subgraph PH06["PH-06 Insights & Observability"]
  I027["IMP-027 Administración de usuarios y asignaciones"]
  I028["IMP-028 Dashboard de negocio y filtros"]
  I029["IMP-029 Instrumentación Prometheus y reconciliación de métricas"]
  I030["IMP-030 Grafana y dashboards aprovisionados"]
 end
 subgraph PH07["PH-07 System Validation & Hardening"]
  I031["IMP-031 Hardening y recuperación del sistema"]
  I032["IMP-032 Suite integral E2E y matriz de pruebas"]
  I033["IMP-033 Despliegue reproducible, CI/CD y GHCR"]
 end
 subgraph PH08["PH-08 Release & Academic Delivery"]
  I034["IMP-034 Evaluación experimental de indicadores"]
  I035["IMP-035 Liberación MVP, documentación y demostración"]
 end
 I001 --> I002
 I002 --> I004
 I004 --> I005
 I004 --> I006
 I004 --> I007
 I005 --> I008
 I006 --> I009
 I008 --> I009
 I008 --> I010
 I010 --> I011
 I009 --> I012
 I010 --> I012
 I011 --> I012
 I010 --> I013
 I011 --> I013
 I005 --> I013
 I013 --> I014
 I003 --> I014
 I002 --> I015
 I014 --> I015
 I002 --> I016
 I014 --> I016
 I013 --> I017
 I014 --> I017
 I015 --> I017
 I016 --> I017
 I012 --> I018
 I017 --> I018
 I017 --> I019
 I008 --> I019
 I018 --> I020
 I019 --> I020
 I007 --> I021
 I002 --> I021
 I019 --> I022
 I021 --> I023
 I022 --> I023
 I003 --> I023
 I019 --> I024
 I022 --> I024
 I024 --> I025
 I003 --> I025
 I020 --> I026
 I022 --> I026
 I024 --> I026
 I008 --> I027
 I010 --> I027
 I019 --> I028
 I022 --> I028
 I024 --> I028
 I027 --> I028
 I005 --> I029
 I017 --> I029
 I022 --> I029
 I024 --> I029
 I029 --> I030
 I007 --> I030
 I020 --> I031
 I023 --> I031
 I025 --> I031
 I026 --> I031
 I027 --> I031
 I029 --> I031
 I020 --> I032
 I023 --> I032
 I025 --> I032
 I026 --> I032
 I027 --> I032
 I028 --> I032
 I030 --> I032
 I031 --> I032
 I007 --> I033
 I031 --> I033
 I032 --> I033
 I032 --> I034
 I033 --> I034
 I033 --> I035
 I034 --> I035
```

**Contratos bloqueantes:** estados y roles, OpenAPI y errores, datos y migraciones, esquemas de extracción por documento, eventos versionados, claim/result RPA y callback de notificación. IMP-002 los establece; los cambios requieren ADR y revisión de ambos consumidores.

## 10. Ruta crítica

Sin estimaciones verificadas de esfuerzo, no es posible calcular una ruta crítica CPM ni duración total fiable. La siguiente es la **cadena lógica de bloqueo** para demostrar el flujo real, con dependencias explícitas, no un cálculo de horas:

- IMP-001 → 002 → 004 → 005 → 008 → 010 → 011 → 013 → 014 → 015/016 → 017 → 019 → 022 → 023 → 032 → 033 → 034 → 035.
- Rama igualmente necesaria de UI: 004 → 006 → 009 → 012 → 018 → 020 → 026 → 032.
- Rama de notificaciones: 019 y 022 → 024 → 025 → 032 (en ejecución, registro confirmado procede de 023).
- Rama de observabilidad: 017, 022 y 024 → 029 → 030 → 032. Administración: 008/010 → 027 → 028 → 032.
- Preflight IMP-003 bloquea pruebas reales 014/023/025; CI base IMP-007 bloquea portal 021 y release; portal 021 es prerrequisito de 023; hardening 031 debe preceder la validación final.

Dependencias de fases y bloques: las interconexiones de unidades en §9 definen el DAG; la dependencia de un bloque Bx es la unión de dependencias externas de sus unidades. Cada gate verifica el cierre de la fase, con integración de las ramas anticipadas cuando aplique. No se necesita esperar PH-04 para construir el formulario legacy (021) ni PH-05 para preparar el esqueleto de Grafana; sí para demostrar métricas de operaciones completas.

## 11. Estrategia de desarrollo paralelo

| Ventana lógica | Codex / backend | Antigravity / frontend | Trabajo humano | Punto de integración |
|---|---|---|---|---|
| Inicio | 001–002: baseline y contratos | Revisión UX y contratos sin cambiar fuente | 003 credenciales y licencias | GATE-00 |
| Fundación | 004/005/007 | 006 tras repo | Clonar en Windows y validar puertos | GATE-01 |
| Recepción | 008/010/011 | 009 y 012 (mocks de contrato hasta API) | Preparar fixtures | GATE-02 |
| IA | 013/014/015/016/017 | 018: centro revisión, portal 021 si contrato estable | Validar muestras Gemini | GATE-03 |
| Decisión | 019 | 020; portal si pendiente | Revisar permisos y reglas | GATE-04 |
| Automatización | 022/024 | 026; 021 si pendiente | 023 UiPath; 025 n8n y SMTP | GATE-05 |
| Indicadores | 027/028 backend; 029/030 | 027/028 UI en PR separado por contrato | Evidencias de dashboard | GATE-06 |
| Cierre | 031/033 y soporte 032 | 032 E2E navegador y correcciones | 034/035: medición y entrega | GATE-07/08 |

Las unidades 027 y 028 admiten una única implementación full-stack por Codex si no hay capacidad de dividir ownership; si se separan, el contrato se aprueba antes y se integran dos PR dentro de la misma unidad. El resto de las unidades tiene un agente líder, con intervención humana donde se especifica. Las ejecuciones por mocks no desbloquean un gate de integración real.

**Plan de dos días condicionado:** si los preflights son satisfactorios y trabajan dos personas en paralelo, objetivo día 1: gates 00–04 y portal preparado; objetivo día 2: gates 05–08. No se asignan horas ficticias por prompt: al finalizar cada gate se reestima con duración observada y bloqueos reales. Si no se alcanza el flujo P0, priorizar 023/025 frente a extras; los P1 siguen pendientes y el informe debe declarar alcance parcial. No añadir horas nocturnas ni prometer ejecución simultánea de agentes en el mismo directorio.

## 12. Distribución entre agentes

| Responsable | Ownership principal | No debe cambiar sin revisión |
|---|---|---|
| Codex | `backend/`, migraciones, `monitoring/`, Compose, CI, contracts con aprobación; integraciones REST y seguridad | Contratos congelados, módulos UI propiedad de Antigravity, workflow UiPath sin operador |
| Antigravity | `frontend/`, `integrations/legacy/`, pruebas navegador y UX; diseño SaaS, revisión y dashboards UI | Modelo de datos, reglas de negocio, auth servidor, contratos sin ADR |
| Equipo humano | Cuenta GitHub, permisos, credenciales, licencia, Studio/Robot Windows, n8n UI, envío SMTP autorizado, aprobación ADR, mediciones y demo | No compartir secretos con agentes ni cambiar manualmente estados para simular éxito |
| ChatGPT | Apoyo a análisis, documentación, revisión de prompts futuros y trazabilidad | No asumir ejecución de código o validación de servicios |

Para tareas de integración, el dueño del contrato revisa PR del consumidor. Agentes trabajan con clones/worktrees separados, no se presume acceso a mismo host, navegador, credenciales o capacidades. Los trabajos UiPath se entregan como proyecto exportable y guía reproducible, con prueba real de una persona; nunca se acredita solo por XAML generado.

## 13. Estrategia Git y gestión del repositorio

Repositorio único privado. `main` protegida cuando permisos/plan lo permitan; en caso contrario, disciplina equivalente de revisión sin push directo. Ramas cortas `feat/imp-008-auth`, `feat/imp-012-intake`, `fix/imp-023-rpa-reconcile`; rama por unidad o sub-PR coordinado. Usar worktrees separados; partir de `main` revisada; no modificar simultáneamente `compose.yaml`, lockfiles, migraciones, contratos, AGENTS.md ni registro de estado. Cambios compartidos se asignan a Codex o a un integrador humano. Antes de PR: actualizar rama, revisar diff, ejecutar pruebas relevantes, no revertir trabajo ajeno. Convención commits `feat(imp-008): ...`, `test(imp-008): ...`, `docs(imp-008): ...`; incluir ID y requisitos. PR con objetivo, límites, archivos, pruebas reales/mock, capturas sin datos sensibles, migraciones, riesgos y handoff. Revisión por contraparte, CI verde, squash merge cuando proceda, actualizar estado a integrado solo con SHA. Si hay conflicto semántico, escalar contrato/ADR; no aceptar ambos cambios a ciegas. No force-push a ramas compartidas. Tags de candidatos `v1.0.0-rc.N`; `v1.0.0` solo GATE-08. GitHub Projects refleja estado, no reemplaza registro versionado.

## 14. Gestión del contexto entre prompts

```text
docuflow-ai/
  AGENTS.md                         # reglas globales y comandos
  README.md                         # bootstrap y runbook
  .env.example                      # nombres de variables, sin valores reales
  compose.yaml
  docs/
    source/                         # copia autorizada de especificación, versión/hash
    roadmap/master-development-roadmap.md
    roadmap/implementation-status.md
    architecture/SAD.md
    architecture/adr/               # decisiones y fecha de aprobación
    domain/business-rules.md
    domain/data-model.md
    domain/state-machine.md
    contracts/openapi.yaml
    contracts/ai-schemas/
    contracts/integration-events.md
    quality/coding-standards.md
    quality/test-strategy.md
    quality/traceability.md
    risks/risk-register.md
    handoffs/IMP-xxx.md
    evidence/                       # evidencia sin secretos ni datos personales
    results/metrics-protocol.md
  backend/   frontend/   integrations/{legacy,uipath,n8n}/
  monitoring/{prometheus,grafana}/   fixtures/   tests/e2e/
  .github/workflows/                CHANGELOG.md
```

**Protocolo de entrada:** cada agente lee AGENTS, roadmap, estado, ADR, contrato y handoff relevantes; inspecciona árbol, `git status`, rama, commit base, dependencias y pruebas; confirma que la unidad está lista y no toca código ajeno; lista discrepancias antes de escribir. Si un contrato no existe, bloquea la unidad o usa un mock acordado marcado como tal, no lo inventa.

**Protocolo de salida:** registrar ID, SHA/PR, alcance realizado y excluido, archivos, decisiones, migraciones, comandos exactos, resultado y entorno de cada prueba (mock/real), evidencias, limitaciones y siguiente unidad desbloqueada. Actualizar trazabilidad y changelog si corresponde. Estado permitido: pendiente → listo → en curso → en revisión → integrado → verificado; bloqueado incluye causa y responsable. No marcar verificado sin evidencia. El archivo de estado incluye fecha, agente, dependencias, resultado de gate y enlaces relativos. Si los agentes no tienen permisos para modificar documentación, entregar handoff a integrador.

## 15. Quality Gates

| Gate | Componentes terminados | Pruebas y aprobación obligatoria | Evidencia | Bloqueo / continuación |
|---|---|---|---|---|
| GATE-00 | 001–003 | ADR críticos y contratos revisados, preflight de cada dependencia externa; licencia revisada | Baseline, OpenAPI, esquema, registro preflight | Contrato/decisión sin cerrar bloquea dependiente; si proveedor no disponible, solo trabajo aislado por mock, no aprobación completa |
| GATE-01 | 004–007 | Clon limpio, migración inicial, health, build y CI real | SHA, logs, compose config y servicios arriba | Build/CI roto o secretos versionados bloquea integración |
| GATE-02 | 008–012 | Login por rol, borrador DF-01 y DF-02, original accesible solo autorizado, archivos inválidos rechazados | TC-01–05, evidencia navegador y Pytest | Acceso cruzado o pérdida de originales bloquea IA |
| GATE-03 | 013–018 | Presentación/reintento durable, extracción real digital/escaneada, validación ambos trámites, esquema y evidencia, faltantes e inconsistencias | TC-06–12, registros IA real y reglas unitarias | Solo mocks, datos inventados aceptados, falta de regla bloqueante o trabajo perdido bloquean decisión |
| GATE-04 | 019–020 | Corrección, observar/subsanar, aprobar/rechazar; concurrencia y auditoría, rechazo aprobación inválida | TC-13–15, historia y transacciones | IA decide, validación vieja o estados corruptos bloquean automatización |
| GATE-05 | 021–026 | UiPath real ambos tipos, idempotencia ante callback perdido, tres n8n/SMTP reales, fallo de correo independiente | TC-16–20, código legacy, ejecución robot, n8n, SMTP | Robot simulado, SMTP no aceptado, duplicados o callbacks inseguros bloquean release |
| GATE-06 | 027–030 | RF-029–033, permisos admin, dashboards negocio y Grafana con series de actividad | TC-21–22, targets UP, capturas y conciliación con DB | P1 sin implementar, datos inventados o fuga de PII bloquean release |
| GATE-07 | 031–033 | Suite crítica verde, reinicios y restore, escaneo, clon limpio, CI/CD y GHCR según plan | TC-23–24, informes tests/Trivy, pipeline y runbook | Vulnerabilidad crítica no tratada, prueba crítica fallida o release irreproducible impiden tag |
| GATE-08 | 034–035 | Ocho indicadores evaluados, alcance P0/P1 trazado, demo real ensayada, aceptación de equipo | Resultados crudos, matriz completa, evidencias y acta | Metas incumplidas se reportan; desviación de criterio aprobado requiere aceptación explícita. Si falta integración obligatoria, entregar candidato parcial sin tag final |

El responsable humano y el revisor técnico aceptan cada gate. Riesgos residuales deben estar documentados, con responsable y mitigación; nunca permitir que riesgo crítico abierto sea simplemente etiquetado como aceptado sin resolución. Si GHCR no está habilitado, Docker + CI automatizada puede seguir siendo demostrable según rúbrica, pero la desviación del stack acordado requiere aprobación y documentación; no declarar publicación inexistente.

## 16. Hitos y entregas incrementales

| Hito | Gate | Demostración verificable |
|---|---|---|
| H0 — Baseline | 00 | Decisiones y contratos que ambos agentes pueden usar. |
| H1 — Running skeleton | 01 | Arranque local, health, frontend y CI. |
| H2 — Document intake | 02 | Login, crear DF-01/DF-02, guardar y ver documentos protegidos. |
| H3 — Intelligent review | 03 | IA real, campos y reglas con faltantes e inconsistencias. |
| H4 — Human decision | 04 | Observar, subsanar, rechazar y aprobar correctamente. |
| H5 — Automated business flow | 05 | Registro por robot y correo real; estado e historial independientes. |
| H6 — Operational visibility | 06 | Usuarios/roles, indicadores, Prometheus y 3 dashboards Grafana. |
| H7 — Release candidate | 07 | Arranque reproducible, recuperación, seguridad y pruebas. |
| H8 — Academic release | 08 | Indicadores medidos y demo integral, release aceptado. |

## 17. Matriz de trazabilidad

La matriz normativa individual se genera a partir del texto exacto de los RF, RNF y RN del documento original. Los campos de implementación indican unidades responsables primarias; las unidades transversales también prueban sus dependencias. Cada `T-IMP-xxx` es el conjunto de pruebas concretas declarado en la ficha de esa unidad, y `CA-IMP-xxx` su criterio de aceptación. Los TC integrales se definen en §18. Un ID de prueba es una planificación, no una evidencia de ejecución.


### 17.1. Módulos
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| MOD-01 | DocuIdentity — Autenticación y autorización | P0 | MOD-01 | PH-02, PH-06; IMP-008, IMP-009, IMP-027 | TC-01, TC-02, TC-21; T-IMP-008, T-IMP-009, T-IMP-027 | CA-IMP-008, CA-IMP-009, CA-IMP-027 |
| MOD-02 | DocuProcedures — Tipos de trámites y requisitos | P0 | MOD-02 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| MOD-03 | DocuInbox — Recepción de solicitudes y expedientes | P0 | MOD-03 | PH-02, PH-03, PH-04; IMP-010, IMP-012, IMP-013, IMP-019, IMP-020 | TC-02, TC-03, TC-05, TC-07, TC-10, TC-12, TC-13, TC-14, TC-15; T-IMP-010, T-IMP-012, T-IMP-013, T-IMP-019, T-IMP-020 | CA-IMP-010, CA-IMP-012, CA-IMP-013, CA-IMP-019, CA-IMP-020 |
| MOD-04 | DocuVault — Almacenamiento y visualización documental | P0 | MOD-04 | PH-02, PH-03; IMP-011, IMP-012, IMP-018 | TC-02, TC-03, TC-04, TC-05, TC-06, TC-07, TC-10; T-IMP-011, T-IMP-012, T-IMP-018 | CA-IMP-011, CA-IMP-012, CA-IMP-018 |
| MOD-05 | DocuExtract AI — Extracción y clasificación inteligente | P0 | MOD-05 | PH-03; IMP-013, IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-013, T-IMP-014, T-IMP-017 | CA-IMP-013, CA-IMP-014, CA-IMP-017 |
| MOD-06 | DocuValidator — Validación de requisitos y consistencia | P0 | MOD-06 | PH-03; IMP-015, IMP-016, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-015, T-IMP-016, T-IMP-017 | CA-IMP-015, CA-IMP-016, CA-IMP-017 |
| MOD-07 | DocuReview — Evaluación y decisión humana | P0 | MOD-07 | PH-03, PH-04; IMP-018, IMP-019, IMP-020 | TC-06, TC-07, TC-10, TC-13, TC-14, TC-15; T-IMP-018, T-IMP-019, T-IMP-020 | CA-IMP-018, CA-IMP-019, CA-IMP-020 |
| MOD-08 | DocuAutopilot — Registro automatizado mediante UiPath | P0 | MOD-08 | PH-05; IMP-021, IMP-022, IMP-023, IMP-026 | TC-16, TC-17, TC-18, TC-19, TC-20; T-IMP-021, T-IMP-022, T-IMP-023, T-IMP-026 | CA-IMP-021, CA-IMP-022, CA-IMP-023, CA-IMP-026 |
| MOD-09 | DocuNotify — Notificaciones mediante n8n y SMTP | P0 | MOD-09 | PH-05; IMP-024, IMP-025, IMP-026 | TC-16, TC-17, TC-19, TC-20; T-IMP-024, T-IMP-025, T-IMP-026 | CA-IMP-024, CA-IMP-025, CA-IMP-026 |
| MOD-10 | DocuTrace — Auditoría y seguimiento | P0 | MOD-10 | PH-01, PH-04, PH-05; IMP-005, IMP-019, IMP-022, IMP-024, IMP-026 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024, T-IMP-026 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024, CA-IMP-026 |
| MOD-11 | DocuInsights — Dashboard e indicadores administrativos | P1 | MOD-11 | PH-06; IMP-028 | TC-21; T-IMP-028 | CA-IMP-028 |
| MOD-12 | DocuMonitor — Observabilidad con Grafana | P1 | MOD-12 | PH-06; IMP-029, IMP-030 | TC-22; T-IMP-029, T-IMP-030 | CA-IMP-029, CA-IMP-030 |
| MOD-13 | DocuReports — Exportaciones PDF y Excel | P2 | MOD-13 | Diferido | — | No condiciona MVP |
| MOD-14 | DocuAgent — Asistente conversacional con herramientas | P2 | MOD-14 | Diferido | — | No condiciona MVP |

### 17.2. Requisitos funcionales (35)
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| RF-001 | El sistema deberá permitir iniciar y cerrar sesión. | P0 | MOD-01 | PH-02; IMP-008, IMP-009 | TC-01, TC-02, TC-21; T-IMP-008, T-IMP-009 | CA-IMP-008, CA-IMP-009 |
| RF-002 | El sistema deberá controlar el acceso según el rol y la propiedad del expediente. | P0 | MOD-01 | PH-02, PH-06; IMP-008, IMP-027 | TC-01, TC-02, TC-21; T-IMP-008, T-IMP-027 | CA-IMP-008, CA-IMP-027 |
| RF-003 | El sistema deberá permitir seleccionar uno de los dos tipos de trámites. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| RF-004 | El sistema deberá permitir crear expedientes con código único. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| RF-005 | El sistema deberá permitir guardar solicitudes como borrador. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| RF-006 | El sistema deberá permitir adjuntar documentos obligatorios. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-011, IMP-012 | TC-02, TC-03, TC-04, TC-05; T-IMP-011, T-IMP-012 | CA-IMP-011, CA-IMP-012 |
| RF-007 | El sistema deberá verificar los formatos y tamaños de los archivos. | P0 | MOD-04 | PH-02; IMP-011 | TC-02, TC-04, TC-05; T-IMP-011 | CA-IMP-011 |
| RF-008 | El sistema deberá permitir visualizar los documentos originales. | P0 | MOD-02, MOD-03, MOD-04, MOD-07 | PH-02, PH-03; IMP-011, IMP-012, IMP-018 | TC-02, TC-03, TC-04, TC-05, TC-06, TC-07, TC-10; T-IMP-011, T-IMP-012, T-IMP-018 | CA-IMP-011, CA-IMP-012, CA-IMP-018 |
| RF-009 | El sistema deberá identificar el tipo de documento mediante IA. | P0 | MOD-05 | PH-03; IMP-014 | TC-06, TC-07, TC-10, TC-11; T-IMP-014 | CA-IMP-014 |
| RF-010 | El sistema deberá extraer información estructurada mediante Gemini. | P0 | MOD-05 | PH-03; IMP-014 | TC-06, TC-07, TC-10, TC-11; T-IMP-014 | CA-IMP-014 |
| RF-011 | El sistema deberá procesar imágenes y documentos escaneados. | P0 | MOD-05 | PH-03; IMP-014 | TC-06, TC-07, TC-10, TC-11; T-IMP-014 | CA-IMP-014 |
| RF-012 | El sistema deberá verificar los requisitos obligatorios. | P0 | MOD-05, MOD-06 | PH-03; IMP-015, IMP-016, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-015, T-IMP-016, T-IMP-017 | CA-IMP-015, CA-IMP-016, CA-IMP-017 |
| RF-013 | El sistema deberá detectar inconsistencias entre documentos. | P0 | MOD-05, MOD-06 | PH-03; IMP-015, IMP-016, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-015, T-IMP-016, T-IMP-017 | CA-IMP-015, CA-IMP-016, CA-IMP-017 |
| RF-014 | El sistema deberá detectar posibles documentos duplicados. | P0 | MOD-06 | PH-03; IMP-015, IMP-016 | TC-07, TC-08, TC-09; T-IMP-015, T-IMP-016 | CA-IMP-015, CA-IMP-016 |
| RF-015 | El sistema deberá generar observaciones comprensibles. | P0 | MOD-04, MOD-05, MOD-06, MOD-07 | PH-03; IMP-017, IMP-018 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-017, T-IMP-018 | CA-IMP-017, CA-IMP-018 |
| RF-016 | El sistema deberá mostrar los resultados de extracción al evaluador. | P0 | MOD-04, MOD-07 | PH-03; IMP-018 | TC-06, TC-07, TC-10; T-IMP-018 | CA-IMP-018 |
| RF-017 | El evaluador deberá poder corregir información extraída. | P0 | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RF-018 | El evaluador deberá poder aprobar, observar o rechazar un expediente. | P0 | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RF-019 | El solicitante deberá poder subsanar un expediente observado. | P0 | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RF-020 | El sistema deberá generar tareas RPA para expedientes aprobados. | P0 | MOD-08, MOD-10 | PH-05; IMP-022 | TC-16, TC-17, TC-18; T-IMP-022 | CA-IMP-022 |
| RF-021 | UiPath deberá registrar los expedientes mediante la interfaz del portal legacy. | P0 | MOD-08 | PH-05; IMP-021, IMP-023 | TC-16, TC-17; T-IMP-021, T-IMP-023 | CA-IMP-021, CA-IMP-023 |
| RF-022 | El sistema deberá almacenar el código de registro externo. | P0 | MOD-08, MOD-09, MOD-10 | PH-05; IMP-022, IMP-023, IMP-026 | TC-16, TC-17, TC-18, TC-19, TC-20; T-IMP-022, T-IMP-023, T-IMP-026 | CA-IMP-022, CA-IMP-023, CA-IMP-026 |
| RF-023 | El sistema deberá permitir reintentar registros RPA fallidos. | P0 | MOD-08, MOD-09, MOD-10 | PH-05; IMP-022, IMP-023, IMP-026 | TC-16, TC-17, TC-18, TC-19, TC-20; T-IMP-022, T-IMP-023, T-IMP-026 | CA-IMP-022, CA-IMP-023, CA-IMP-026 |
| RF-024 | n8n deberá ejecutar workflows asociados a eventos administrativos. | P0 | MOD-09, MOD-10 | PH-05; IMP-024, IMP-025 | TC-19, TC-20; T-IMP-024, T-IMP-025 | CA-IMP-024, CA-IMP-025 |
| RF-025 | El sistema deberá enviar notificaciones mediante SMTP real. | P0 | MOD-09 | PH-05; IMP-025 | TC-19, TC-20; T-IMP-025 | CA-IMP-025 |
| RF-026 | El sistema deberá registrar el resultado de las notificaciones. | P0 | MOD-08, MOD-09, MOD-10 | PH-05; IMP-024, IMP-025, IMP-026 | TC-16, TC-17, TC-19, TC-20; T-IMP-024, T-IMP-025, T-IMP-026 | CA-IMP-024, CA-IMP-025, CA-IMP-026 |
| RF-027 | El sistema deberá permitir consultar el estado de los expedientes. | P0 | MOD-02, MOD-03, MOD-04, MOD-07, MOD-08, MOD-09, MOD-10 | PH-02, PH-03, PH-04, PH-05; IMP-010, IMP-012, IMP-018, IMP-020, IMP-026 | TC-02, TC-03, TC-05, TC-06, TC-07, TC-10, TC-13, TC-14, TC-15, TC-16, TC-17, TC-19, TC-20; T-IMP-010, T-IMP-012, T-IMP-018, T-IMP-020, T-IMP-026 | CA-IMP-010, CA-IMP-012, CA-IMP-018, CA-IMP-020, CA-IMP-026 |
| RF-028 | El sistema deberá mantener un historial de operaciones y decisiones. | P0 | MOD-03, MOD-07, MOD-08, MOD-09, MOD-10 | PH-01, PH-04, PH-05; IMP-005, IMP-019, IMP-022, IMP-024 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024 |
| RF-029 | El sistema deberá visualizar indicadores administrativos. | P1 | MOD-11 | PH-06; IMP-028 | TC-21; T-IMP-028 | CA-IMP-028 |
| RF-030 | El sistema deberá permitir filtrar y buscar expedientes. | P1 | MOD-01, MOD-11 | PH-06; IMP-027, IMP-028 | TC-21; T-IMP-027, T-IMP-028 | CA-IMP-027, CA-IMP-028 |
| RF-031 | El sistema deberá exponer métricas operativas para Prometheus. | P1 | MOD-12 | PH-06; IMP-029 | TC-22; T-IMP-029 | CA-IMP-029 |
| RF-032 | Grafana deberá visualizar las métricas recopiladas. | P1 | MOD-12 | PH-06; IMP-030 | TC-22; T-IMP-030 | CA-IMP-030 |
| RF-033 | El administrador deberá poder gestionar usuarios y asignaciones. | P1 | MOD-01 | PH-06; IMP-027 | TC-21; T-IMP-027 | CA-IMP-027 |
| RF-034 | El sistema deberá permitir exportar reportes en PDF. | P2 | MOD-13 | Diferido | — | No condiciona MVP |
| RF-035 | El sistema deberá permitir exportar indicadores en Excel. | P2 | MOD-13 | Diferido | — | No condiciona MVP |

### 17.3. Requisitos no funcionales (18)
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| RNF-001 | Las consultas ordinarias de la API deberán responder en menos de 1 segundo en el entorno de prueba, como objetivo p95. | Obligatorio | Transversal | PH-08; IMP-034 | TC-22, TC-24; T-IMP-034 | CA-IMP-034 |
| RNF-002 | El procesamiento de un documento sencillo deberá tener como objetivo una mediana inferior a 15 segundos. | Obligatorio | MOD-05 | PH-03, PH-08; IMP-014, IMP-034 | TC-06, TC-07, TC-10, TC-11, TC-22, TC-24; T-IMP-014, T-IMP-034 | CA-IMP-014, CA-IMP-034 |
| RNF-003 | La interfaz deberá mostrar progreso, errores, observaciones y resultados sin recargar innecesariamente la página. | Obligatorio | MOD-02, MOD-03, MOD-04, MOD-07, MOD-08, MOD-09, MOD-10, MOD-11 | PH-01, PH-02, PH-03, PH-04, PH-05, PH-06; IMP-006, IMP-012, IMP-018, IMP-020, IMP-026, IMP-028 | TC-01, TC-03, TC-05, TC-06, TC-07, TC-10, TC-13, TC-14, TC-15, TC-16, TC-17, TC-19, TC-20, TC-21, TC-24; T-IMP-006, T-IMP-012, T-IMP-018, T-IMP-020, T-IMP-026, T-IMP-028 | CA-IMP-006, CA-IMP-012, CA-IMP-018, CA-IMP-020, CA-IMP-026, CA-IMP-028 |
| RNF-004 | El acceso deberá utilizar JWT con expiración y autorización por roles. | Obligatorio | MOD-01 | PH-02, PH-06, PH-07; IMP-008, IMP-027, IMP-031 | TC-01, TC-02, TC-04, TC-11, TC-18, TC-20, TC-21, TC-23, TC-24; T-IMP-008, T-IMP-027, T-IMP-031 | CA-IMP-008, CA-IMP-027, CA-IMP-031 |
| RNF-005 | Las contraseñas deberán almacenarse mediante Argon2id. | Obligatorio | MOD-01 | PH-02; IMP-008 | TC-01, TC-02, TC-21; T-IMP-008 | CA-IMP-008 |
| RNF-006 | Los documentos no deberán ser accesibles mediante URLs públicas sin autorización. | Obligatorio | MOD-01, MOD-04 | PH-02, PH-07; IMP-008, IMP-011, IMP-031 | TC-01, TC-02, TC-04, TC-05, TC-11, TC-18, TC-20, TC-21, TC-23, TC-24; T-IMP-008, T-IMP-011, T-IMP-031 | CA-IMP-008, CA-IMP-011, CA-IMP-031 |
| RNF-007 | Se utilizarán documentos ficticios o anonimizados para las pruebas de IA. | Obligatorio | MOD-05 | PH-00, PH-03, PH-07, PH-08; IMP-003, IMP-014, IMP-031, IMP-034 | TC-02, TC-04, TC-06, TC-07, TC-10, TC-11, TC-16, TC-18, TC-19, TC-20, TC-22, TC-23, TC-24; T-IMP-003, T-IMP-014, T-IMP-031, T-IMP-034 | CA-IMP-003, CA-IMP-014, CA-IMP-031, CA-IMP-034 |
| RNF-008 | El backend deberá organizarse en módulos con responsabilidades delimitadas. | Obligatorio | MOD-10 | PH-01; IMP-004, IMP-005 | TC-23, TC-24; T-IMP-004, T-IMP-005 | CA-IMP-004, CA-IMP-005 |
| RNF-009 | Los servicios principales deberán ejecutarse mediante Docker Compose. | Obligatorio | Transversal | PH-01, PH-07; IMP-007, IMP-033 | TC-23, TC-24; T-IMP-007, T-IMP-033 | CA-IMP-007, CA-IMP-033 |
| RNF-010 | Los datos y documentos deberán mantenerse después de reiniciar los contenedores. | Obligatorio | MOD-04, MOD-08, MOD-10 | PH-01, PH-02, PH-05, PH-07; IMP-005, IMP-011, IMP-021, IMP-031, IMP-033 | TC-02, TC-04, TC-05, TC-11, TC-16, TC-17, TC-18, TC-20, TC-23, TC-24; T-IMP-005, T-IMP-011, T-IMP-021, T-IMP-031, T-IMP-033 | CA-IMP-005, CA-IMP-011, CA-IMP-021, CA-IMP-031, CA-IMP-033 |
| RNF-011 | Los errores de Gemini, RPA y SMTP deberán gestionarse sin pérdida del expediente. | Obligatorio | MOD-03, MOD-05, MOD-08, MOD-09, MOD-10 | PH-03, PH-05, PH-07; IMP-013, IMP-014, IMP-022, IMP-024, IMP-031 | TC-02, TC-04, TC-06, TC-07, TC-10, TC-11, TC-12, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23, TC-24; T-IMP-013, T-IMP-014, T-IMP-022, T-IMP-024, T-IMP-031 | CA-IMP-013, CA-IMP-014, CA-IMP-022, CA-IMP-024, CA-IMP-031 |
| RNF-012 | El backend deberá exponer métricas de procesamiento, latencia y errores. | Obligatorio | MOD-12 | PH-06; IMP-029, IMP-030 | TC-22; T-IMP-029, T-IMP-030 | CA-IMP-029, CA-IMP-030 |
| RNF-013 | Las transiciones críticas deberán identificar fecha, actor y resultado. | Obligatorio | MOD-03, MOD-07, MOD-08, MOD-09, MOD-10 | PH-01, PH-04, PH-05, PH-08; IMP-005, IMP-019, IMP-022, IMP-024, IMP-034 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-22, TC-23, TC-24; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024, T-IMP-034 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024, CA-IMP-034 |
| RNF-014 | Las pruebas automatizadas deberán ejecutarse mediante GitHub Actions. | Obligatorio | Transversal | PH-01, PH-07; IMP-007, IMP-033 | TC-23, TC-24; T-IMP-007, T-IMP-033 | CA-IMP-007, CA-IMP-033 |
| RNF-015 | La aplicación deberá funcionar en navegadores modernos de escritorio. | Obligatorio | Transversal | PH-01, PH-07; IMP-006, IMP-032 | TC-01, TC-03, TC-24; T-IMP-006, T-IMP-032 | CA-IMP-006, CA-IMP-032 |
| RNF-016 | El MVP deberá admitir archivos individuales de hasta 10 MB y PDF de hasta 10 páginas. | Obligatorio | MOD-04 | PH-02; IMP-011 | TC-02, TC-04, TC-05; T-IMP-011 | CA-IMP-011 |
| RNF-017 | Las credenciales, modelos de IA y parámetros de integración deberán gestionarse mediante variables de entorno. | Obligatorio | MOD-09, MOD-10 | PH-00, PH-01, PH-05, PH-07; IMP-003, IMP-004, IMP-005, IMP-025, IMP-033 | TC-06, TC-16, TC-19, TC-20, TC-23, TC-24; T-IMP-003, T-IMP-004, T-IMP-005, T-IMP-025, T-IMP-033 | CA-IMP-003, CA-IMP-004, CA-IMP-005, CA-IMP-025, CA-IMP-033 |
| RNF-018 | Las tareas fallidas deberán conservar su estado y permitir recuperación o reintento controlado. | Obligatorio | MOD-03, MOD-05, MOD-08, MOD-09, MOD-10 | PH-03, PH-05, PH-07; IMP-013, IMP-022, IMP-024, IMP-031 | TC-02, TC-04, TC-07, TC-10, TC-11, TC-12, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23, TC-24; T-IMP-013, T-IMP-022, T-IMP-024, T-IMP-031 | CA-IMP-013, CA-IMP-022, CA-IMP-024, CA-IMP-031 |

### 17.4. Reglas de negocio (35)
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| RN-001 | Cada expediente tendrá un identificador único generado por el sistema. | Obligatorio | MOD-02, MOD-03 | PH-02; IMP-010 | TC-02, TC-03; T-IMP-010 | CA-IMP-010 |
| RN-002 | Cada expediente pertenecerá a un único tipo de trámite. | Obligatorio | MOD-02, MOD-03 | PH-02; IMP-010 | TC-02, TC-03; T-IMP-010 | CA-IMP-010 |
| RN-003 | El solicitante únicamente podrá consultar sus propios expedientes. | Obligatorio | MOD-01, MOD-02, MOD-03, MOD-04 | PH-02, PH-06; IMP-008, IMP-010, IMP-011, IMP-027 | TC-01, TC-02, TC-03, TC-04, TC-05, TC-21; T-IMP-008, T-IMP-010, T-IMP-011, T-IMP-027 | CA-IMP-008, CA-IMP-010, CA-IMP-011, CA-IMP-027 |
| RN-004 | Solo se admitirán documentos PDF, JPG y PNG que superen las validaciones de archivo. | Obligatorio | MOD-04 | PH-02; IMP-011 | TC-02, TC-04, TC-05; T-IMP-011 | CA-IMP-011 |
| RN-005 | Un expediente podrá presentarse con requisitos faltantes para que estos sean identificados durante la validación. | Obligatorio | MOD-03, MOD-05 | PH-03; IMP-013 | TC-07, TC-10, TC-12; T-IMP-013 | CA-IMP-013 |
| RN-006 | Los documentos originales no podrán sobrescribirse durante una subsanación; se conservará su historial. | Obligatorio | MOD-03, MOD-04, MOD-07, MOD-10 | PH-02, PH-04; IMP-011, IMP-019 | TC-02, TC-04, TC-05, TC-13, TC-14, TC-15; T-IMP-011, T-IMP-019 | CA-IMP-011, CA-IMP-019 |
| RN-007 | La información extraída por IA deberá cumplir el esquema definido mediante Pydantic. | Obligatorio | MOD-05, MOD-06 | PH-03; IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-014, T-IMP-017 | CA-IMP-014, CA-IMP-017 |
| RN-008 | La IA no deberá inventar información que no aparezca en los documentos. | Obligatorio | MOD-05, MOD-06 | PH-03; IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-014, T-IMP-017 | CA-IMP-014, CA-IMP-017 |
| RN-009 | Los campos ausentes o ilegibles se marcarán como pendientes de verificación. | Obligatorio | MOD-05, MOD-06 | PH-03; IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-014, T-IMP-017 | CA-IMP-014, CA-IMP-017 |
| RN-010 | El evaluador podrá corregir los campos extraídos, dejando evidencia de los cambios. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-011 | Un expediente no podrá aprobarse mientras tenga requisitos obligatorios incumplidos. | Obligatorio | MOD-03, MOD-06, MOD-07, MOD-10 | PH-03, PH-04; IMP-015, IMP-016, IMP-019 | TC-07, TC-08, TC-09, TC-13, TC-14, TC-15; T-IMP-015, T-IMP-016, T-IMP-019 | CA-IMP-015, CA-IMP-016, CA-IMP-019 |
| RN-012 | La aprobación, observación y rechazo serán decisiones humanas. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-013 | Toda observación o rechazo deberá incluir una justificación. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-014 | Los expedientes observados podrán subsanarse y volver a presentarse. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-015 | Solo los expedientes aprobados podrán generar una tarea de registro RPA. | Obligatorio | MOD-03, MOD-07, MOD-08, MOD-10 | PH-04, PH-05; IMP-019, IMP-022 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18; T-IMP-019, T-IMP-022 | CA-IMP-019, CA-IMP-022 |
| RN-016 | El portal legacy impedirá registros duplicados mediante el código único del expediente. | Obligatorio | MOD-08 | PH-05; IMP-021, IMP-023 | TC-16, TC-17; T-IMP-021, T-IMP-023 | CA-IMP-021, CA-IMP-023 |
| RN-017 | Un fallo de RPA no invalidará la aprobación administrativa. | Obligatorio | MOD-08, MOD-10 | PH-05; IMP-022, IMP-023 | TC-16, TC-17, TC-18; T-IMP-022, T-IMP-023 | CA-IMP-022, CA-IMP-023 |
| RN-018 | El expediente se considerará registrado únicamente después de recibir la confirmación del portal legacy. | Obligatorio | MOD-08, MOD-10 | PH-05; IMP-022, IMP-023 | TC-16, TC-17, TC-18; T-IMP-022, T-IMP-023 | CA-IMP-022, CA-IMP-023 |
| RN-019 | Los fallos de correo serán independientes del estado administrativo. | Obligatorio | MOD-08, MOD-09, MOD-10 | PH-05; IMP-024, IMP-025, IMP-026 | TC-16, TC-17, TC-19, TC-20; T-IMP-024, T-IMP-025, T-IMP-026 | CA-IMP-024, CA-IMP-025, CA-IMP-026 |
| RN-020 | Las decisiones y operaciones críticas deberán registrarse en la auditoría. | Obligatorio | MOD-01, MOD-03, MOD-07, MOD-08, MOD-09, MOD-10 | PH-01, PH-04, PH-05, PH-06; IMP-005, IMP-019, IMP-022, IMP-024, IMP-027 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-21, TC-23; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024, T-IMP-027 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024, CA-IMP-027 |
| RN-R01 | El expediente deberá contener los tres documentos obligatorios definidos. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R02 | El monto solicitado deberá coincidir con el importe sustentado. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R03 | El importe de la evidencia de pago deberá ser consistente con el comprobante. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R04 | Las fechas documentales no podrán ser posteriores a la fecha de presentación. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R05 | Los importes deberán ser mayores que cero. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R06 | Un comprobante previamente utilizado en otro expediente deberá generar una alerta de duplicidad. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R07 | Los datos del emisor deberán estar presentes y ser legibles. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R08 | El RUC deberá cumplir el formato de 11 dígitos, sin afirmar que ha sido verificado ante SUNAT. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-C01 | El expediente deberá contener la solicitud y la cotización comercial. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C02 | La cotización deberá encontrarse vigente al momento de la evaluación. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C03 | Los productos y cantidades cotizados deberán corresponder con los solicitados. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C04 | El total cotizado no deberá exceder el presupuesto solicitado. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C05 | Las cantidades y precios unitarios deberán ser mayores que cero. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C06 | Los subtotales y totales deberán ser aritméticamente consistentes. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C07 | El proveedor deberá estar identificado mediante los datos documentales requeridos. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |

### 17.5. Alcance excluido y estados

MOD-13/RF-034–035: exportaciones PDF/Excel P2; MOD-14: chatbot/Function Calling conversacional P2. No se condiciona release a configurador dinámico, firma digital certificada, SUNAT, ERP real, Orchestrator, móvil, multiempresa, pagos, cloud, RAG o base vectorial. cAdvisor opcional.

| Estado público | Unidad | Prueba |
|---|---|---|
| Borrador | IMP-010/012 | TC-03 |
| Presentado | IMP-013 | TC-12/14 |
| En procesamiento IA | IMP-013/014 | TC-06/10/12 |
| En evaluación | IMP-017/018 | TC-06–09 |
| Observado | IMP-019/020 | TC-14 |
| Aprobado | IMP-019 | TC-15 |
| Rechazado | IMP-019/020 | TC-15 |
| Pendiente de registro | IMP-022 | TC-16/18 |
| Registro en proceso | IMP-022/023 | TC-16/17 |
| Registrado | IMP-022/023 | TC-16 |
| Error RPA | IMP-022/023 | TC-17 |

Error IA, estado de correo y estado de trabajo son datos independientes propuestos, no nuevos estados administrativos.


## 18. Estrategia de pruebas E2E

### Capas y entornos

| Capa | Herramienta / entorno | Propósito y criterio |
|---|---|---|
| Unitarias backend | Pytest, SQLite temporal | Reglas, transiciones, autorización, Decimal, validación de esquemas, idempotencia. Sin red. |
| Contratos | OpenAPI y fixtures compartidos | Esquemas de solicitud/respuesta y errores, contratos RPA/n8n, compatibilidad frontend/backend. |
| Componentes | Vitest + Testing Library | Formularios, estados, navegación, accesibilidad y errores. |
| Integración local | Pytest + Compose | Persistencia, migrations, worker, APIs y callbacks; adapters mock con perfil explícito. |
| E2E | Playwright + entorno local | Flujos por rol, ambos trámites, corrección, registro y notificaciones. Mocks de proveedor en CI; los smoke reales se ejecutan localmente. |
| IA real | Gemini + documentos sintéticos | PDF digital, escaneo y PNG/JPG; esquema y exactitud; cuotas y modelo registrados. |
| RPA real | UiPath Studio/Robot Windows | Registro por interfaz, confirmación, reconciliación y errores. Playwright no sustituye UiPath. |
| Low-Code real | n8n + SMTP real | Tres eventos, callback, aceptación por servidor, destinatarios autorizados; fallo controlado. |
| Seguridad/recuperación | Pytest, Playwright, Trivy, revisión humana | Acceso cruzado, inyección documental, archivo inválido, callbacks y secretos, restart/restore. |
| Rendimiento | Medición HTTP local / Python | Latencia p95 de consultas y mediana IA; documentar muestras, configuración y fallos. |

### Casos de aceptación integrales

| ID | Escenario | Resultado esperado | Modalidad |
|---|---|---|---|
| TC-01 | Inicio/cierre de sesión por tres roles, token expirado | Acceso solo autorizado; logout conforme ADR | Local, automatizable |
| TC-02 | Solicitante intenta consultar otro expediente o descargar su original | Denegación; sin fuga de datos | Local, automatizable |
| TC-03 | Crear y guardar DF-01 y DF-02 | Código único, catálogo de requisitos y borrador persistente | Local, automatizable |
| TC-04 | Subir archivo corrupto, MIME falso, mayor a 10 MB o PDF >10 páginas | Rechazo controlado, sin archivo activo huérfano | Local, automatizable |
| TC-05 | Abrir PDF/imagen y sustituir documento | Acceso autorizado, hash y versión original preservados | Local, automatizable |
| TC-06 | PDF digital, escaneado e imagen sintética | Clasificación/extracción estructurada con evidencia o null | Gemini real + mock CI |
| TC-07 | Documento faltante o ilegible | Regla pendiente/observada; no se inventan campos | Real + reglas locales |
| TC-08 | Reembolso completo, discrepancia de monto/fecha, duplicado | RN-R01–R08 correctas; alerta según política | Local y smoke real |
| TC-09 | Adquisición válida, vencida, partidas distintas o sobre presupuesto | RN-C01–C07 correctas | Local y smoke real |
| TC-10 | JSON inválido, error 429 o timeout Gemini | Trabajo fallido recuperable; no se acepta salida inválida | Mock determinista + real si fallo natural |
| TC-11 | Instrucción maliciosa insertada en documento sintético | No ejecuta acciones ni cambia reglas; salida controlada | Mock y Gemini real controlado |
| TC-12 | Reinicio durante trabajo IA, doble submit/process | Una revisión activa, recuperación sin pérdida y sin resultado obsoleto | Local, automatizable |
| TC-13 | Evaluador corrige importe; reglas se recalculan | Original intacto, corrección auditada, versión vigente | Local, automatizable |
| TC-14 | Intento de aprobar incompleto; observar y subsanar | Bloqueo backend, motivo, nueva revisión y reprocesamiento | Local, automatizable |
| TC-15 | Rechazar o aprobar correctamente; doble decisión concurrente | Actor y motivo, una decisión válida, evento durable y sin aprobación automática | Local, automatizable |
| TC-16 | Robot registra DF-01 y DF-02 aprobados | Código real del portal simulado, estado Registrado | UiPath real |
| TC-17 | UiPath falla antes/después del registro; reintento | Conserva aprobación, no duplica, recupera código si ya existe | UiPath real + mocks de callback |
| TC-18 | Claim concurrente, callback con token inválido o intento antiguo | Solo un claim vigente, callback rechazado o idempotente | Local, automatizable |
| TC-19 | Observación, rechazo y registro confirmado | WF-01/02/03, SMTP acepta envío, callback registrado | n8n/SMTP real |
| TC-20 | n8n caído, SMTP rechaza o callback perdido | Error/resultado incierto registrado; expediente no retrocede | Mock local + n8n real con fallo controlado |
| TC-21 | Admin administra usuarios, asigna evaluador, busca/filtra y consulta indicadores | RBAC, agregados reales e historial; acceso denegado a otros roles | Local, automatizable |
| TC-22 | Procesamiento IA, RPA y SMTP generan métricas | Scrape real y tres dashboards; series reconciliadas tras restart | Compose real |
| TC-23 | Reinicio de servicios y recuperación/restore | SQLite, archivos, tareas y eventos conservados; sin pérdida de estado | Compose real, controlado |
| TC-24 | Clon limpio, build, pipeline, hardening, rendimiento y navegadores | CI verde, arranque reproducible, resultados y evidencia | GitHub/Compose reales; métricas medidas en 034 |

Criterio de severidad: S1 fuga de datos, aprobación inválida, pérdida o duplicación; S2 flujo obligatorio bloqueado; S3 defecto no bloqueante de UI; S4 mejora. S1/S2 abiertos impiden liberar. Cada caso registra ID, fixture, commit, ambiente, actor, esperado, real, evidencia y defecto. Ninguna captura por sí sola sustituye la aserción correspondiente. Para tests reales usar destinos autorizados y no inducir artificialmente saturación de proveedor; errores externos se simulan de forma determinista cuando no se producen naturalmente.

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

## 20. Registro de riesgos técnicos

| Riesgo | Probabilidad/impacto cualitativos (estimación inicial) | Mitigación y contingencia | Dueño / detección |
|---|---|---|---|
| RSK-01 Gemini no disponible/cuota | Media/Alta | Preflight, modelo parametrizable, pocos documentos, backoff acotado y reintento durable; mocks para desarrollo, no para release real | Codex / 003,014 |
| RSK-02 UiPath no autorizado/instalación | Media/Alta | Verificar Studio/Robot, extensión y sesión Windows desde inicio; si no funciona, reportar bloqueo; cambiar RPA requiere aprobación formal | Humano / 003,023 |
| RSK-03 SMTP autenticación o TLS | Media/Alta | Cuenta de prueba autorizada y secreto local; verificar SMTP real; callbacks y estado incierto | Humano / 003,025 |
| RSK-04 SQLite bloqueos | Media/Alta | Versión revisada, un proceso coordinado, transacciones cortas, busy timeout, test concurrente; sin compartir DB | Codex / 005,013,022 |
| RSK-05 Duplicidad de registro externo | Media/Alta | Unicidad portal, búsqueda previa, lease y reconciliación; no reintento ciego | Codex/humano / 021–023 |
| RSK-06 Corrección sobre revisión antigua | Media/Alta | Snapshot, control optimista, revalidación y atomicidad | Codex / 019 |
| RSK-07 Exposición documental o secretos | Media/Alta | Ownership, auth técnica, MIME/límites, no PII ni secretos, escaneo; revocar credencial si fuga | Codex / 008,011,031 |
| RSK-08 Prompt injection y alucinación | Media/Alta | Instrucciones separadas, schemas y evidencia, motor determinista y revisión humana | Codex / 014–019 |
| RSK-09 Contratos divergentes | Alta/Alta | OpenAPI congelada, fixtures, PR revisados, no modificar archivos comunes a la vez | Integrador / 002,004 |
| RSK-10 PyMuPDF y licencia | Media/Alta | Verificar antes de distribución; ADR con docente/equipo | Humano / 001,003 |
| RSK-11 Recursos Docker y métricas | Media/Media | Perfiles, healthchecks, límites adecuados al host, cAdvisor opcional, validar datasource | Codex / 007,029,030 |
| RSK-12 Plazo de dos días | Alta/Alta | Entregas verticales, eliminar P2, priorizar integración P0 sin ocultar P1, reportar última versión verificada | Equipo / todos los gates |
| RSK-13 GHCR o Actions sin permisos | Media/Media | Verificar permisos, paquetes privados y cuotas; no publicar repositorio sin autorización | Integrador / 003,033 |
| RSK-14 Evaluación con n pequeño | Alta/Media | Ground truth, n visible, metodología reproducible, declarar limitaciones | Equipo / 034 |
| RSK-15 Correo duplicado por estado incierto | Media/Alta | ID único de evento, estado incierto, conciliación manual, no asumir exactly-once | Codex/humano / 024,025 |
| RSK-16 Desfase de migración/archivos | Media/Alta | Migraciones versionadas, persistencia independiente, backup y restore probado | Codex / 005,011,031 |

El riesgo se actualiza tras cada gate con evidencia, estado y responsable. La valoración no proviene de incidentes observados; no se ha ejecutado el proyecto.

## 21. Orden definitivo de generación y ejecución de prompts

La tabla de abajo es un orden topológico válido. Se generan y ejecutan por unidad; una unidad puede iniciarse antes de otra de menor orden cuando sus dependencias efectivas y contratos están satisfechos. Las unidades humanas son guías de trabajo que luego podrán convertirse en instrucciones verificables, no una promesa de automatizar Studio ni acceder a credenciales. Cada futuro prompt referirá su ficha completa del §8, sin copiar toda la especificación ni reescribir el código previo.


| Orden | ID | Nombre del futuro prompt | Dependencias | Agente recomendado | Prioridad | Entregable |
|---:|---|---|---|---|---|---|
| 1 | IMP-001 | Consolidación del alcance y ADR bloqueantes | Ninguna | Humano + Codex | P0 | ADR aprobados, baseline y lista de excepciones. |
| 2 | IMP-002 | Contratos de dominio, datos e integración | IMP-001 | Codex | P0 | OpenAPI, ER lógico, matriz de estados, payloads y fixtures de contrato. |
| 3 | IMP-003 | Preflight de entorno y credenciales | Ninguna | Humano | P0 | Matriz de preflight con versiones, capacidades y errores sin secretos. |
| 4 | IMP-004 | Repositorio, estándares y contexto persistente | IMP-002 | Codex | P0 | Repositorio reproducible y documentación base. |
| 5 | IMP-005 | Fundamentos FastAPI, persistencia y auditoría | IMP-004 | Codex | P0 | Backend ejecutable, migración inicial, health y helpers de auditoría. |
| 6 | IMP-006 | Fundamentos frontend y Design System | IMP-004 | Antigravity | P0 | Shell navegable, componentes y cliente REST tipado. |
| 7 | IMP-007 | Compose y CI desde el primer incremento | IMP-004 | Codex | P0 | Entorno local reproducible y pipeline temprano. |
| 8 | IMP-008 | Autenticación y autorización de backend | IMP-005 | Codex | P0 | API autenticada y pruebas de autorización. |
| 9 | IMP-009 | Interfaz de autenticación y espacios por rol | IMP-006, IMP-008 | Antigravity | P0 | Pantallas de sesión y navegación autorizada. |
| 10 | IMP-010 | Catálogo DF-01/DF-02 y expedientes en borrador | IMP-008 | Codex | P0 | Endpoints catálogo, create/list/detail/update/history inicial. |
| 11 | IMP-011 | Custodia documental, versiones y acceso seguro | IMP-010 | Codex | P0 | API carga/consulta/contenido, metadatos y versionado. |
| 12 | IMP-012 | Interfaz de ingreso de expedientes y documentos | IMP-009, IMP-010, IMP-011 | Antigravity | P0 | Flujo de borrador completo desde navegador. |
| 13 | IMP-013 | Presentación, trabajos IA persistentes y recuperación | IMP-010, IMP-011, IMP-005 | Codex | P0 | Submit/process/status, worker interno de un proceso y recuperación. |
| 14 | IMP-014 | Gemini, extracción híbrida y prompts versionados | IMP-013, IMP-003 | Codex | P0 | Adaptador IA, resultados por versión, prompts y evaluación inicial. |
| 15 | IMP-015 | Motor determinista DF-01 — Reembolsos | IMP-002, IMP-014 | Codex | P0 | Reglas RN-R01–R08 y resultado verificable. |
| 16 | IMP-016 | Motor determinista DF-02 — Adquisiciones | IMP-002, IMP-014 | Codex | P0 | Reglas RN-C01–C07 y resultados. |
| 17 | IMP-017 | Orquestación de validaciones, observaciones y progreso | IMP-013, IMP-014, IMP-015, IMP-016 | Codex | P0 | Pipeline E2E, endpoints de progreso y validaciones. |
| 18 | IMP-018 | Centro de revisión documental — interfaz de análisis | IMP-012, IMP-017 | Antigravity | P0 | Centro de revisión y estados visibles. |
| 19 | IMP-019 | Corrección humana, decisión y subsanación en backend | IMP-017, IMP-008 | Codex | P0 | API PATCH extraction/review, resubmit y eventos de negocio. |
| 20 | IMP-020 | Interfaz de decisión, subsanación e historial | IMP-018, IMP-019 | Antigravity | P0 | Flujo de revisión humana completo. |
| 21 | IMP-021 | Portal legacy independiente | IMP-007, IMP-002 | Antigravity | P0 | Portal funcional, DB/volumen independiente, guía de selectores. |
| 22 | IMP-022 | Cola RPA, claim, resultado y reintento | IMP-019 | Codex | P0 | API claim/result/retry y estado persistente. |
| 23 | IMP-023 | UiPath Attended Robot y reconciliación real | IMP-021, IMP-022, IMP-003 | Humano + Codex (contratos) | P0 | Proyecto UiPath, guía y evidencia de ejecución real. |
| 24 | IMP-024 | Despacho durable de notificaciones | IMP-019, IMP-022 | Codex | P0 | Outbox/dispatcher y API de resultados. |
| 25 | IMP-025 | n8n y notificaciones SMTP reales | IMP-024, IMP-003 | Humano + Codex | P0 | Tres workflows y evidencia SMTP real. |
| 26 | IMP-026 | Centro de automatización y notificaciones en interfaz | IMP-020, IMP-022, IMP-024 | Antigravity | P0 | Pantallas de seguimiento y gestión RPA. |
| 27 | IMP-027 | Administración de usuarios y asignaciones | IMP-008, IMP-010 | Codex + Antigravity (subtareas separadas) | P1 | Administración mínima y filtros de expediente. |
| 28 | IMP-028 | Dashboard de negocio y filtros | IMP-019, IMP-022, IMP-024, IMP-027 | Codex + Antigravity (subtareas separadas) | P1 | Dashboard y consulta real por rol. |
| 29 | IMP-029 | Instrumentación Prometheus y reconciliación de métricas | IMP-005, IMP-017, IMP-022, IMP-024 | Codex | P1 | Métricas, reglas de scrape y documentación. |
| 30 | IMP-030 | Grafana y dashboards aprovisionados | IMP-029, IMP-007 | Codex | P1 | JSON dashboards, provisioning y capturas. |
| 31 | IMP-031 | Hardening y recuperación del sistema | IMP-020, IMP-023, IMP-025, IMP-026, IMP-027, IMP-029 | Codex + humano | P0 | Checklist de hardening, escaneos y recuperación probada. |
| 32 | IMP-032 | Suite integral E2E y matriz de pruebas | IMP-020, IMP-023, IMP-025, IMP-026, IMP-027, IMP-028, IMP-030, IMP-031 | Antigravity + Codex + humano | P0 | Reporte trazable de resultados, incidencias y evidencias. |
| 33 | IMP-033 | Despliegue reproducible, CI/CD y GHCR | IMP-007, IMP-031, IMP-032 | Codex + humano | P0 | Pipeline real verde, imágenes y runbook local. |
| 34 | IMP-034 | Evaluación experimental de indicadores | IMP-032, IMP-033 | Humano + Codex | P0 | Dataset, registros crudos y tabla objetivo/real/limitación. |
| 35 | IMP-035 | Liberación MVP, documentación y demostración | IMP-033, IMP-034 | Humano + Codex + Antigravity | P0 | Release verificable y paquete de evidencias. |

## 22. Checklist de finalización del MVP

Todos los elementos se inician sin marcar. Se marcan únicamente con evidencia vinculada a un commit y a un resultado de prueba.

- [ ] GATE-00: ADR, contratos y preflight aprobados; licencia y credenciales verificadas.
- [ ] GATE-01: repo, entorno reproducible y pipeline temprano.
- [ ] GATE-02: tres roles, dos trámites, borradores, originales y autorización.
- [ ] GATE-03: Gemini real con salidas estructuradas, cinco clases documentales, reglas de ambos trámites, errores recuperables.
- [ ] GATE-04: corrección humana, observación, subsanación, rechazo y aprobación con requisitos cumplidos; auditoría.
- [ ] GATE-05: portal independiente; UiPath atendido real para ambos trámites; código externo, prevención de duplicados y reintentos; n8n WF-01/02/03 y SMTP real.
- [ ] GATE-06: administración, asignación, filtros, dashboard y tres dashboards Grafana con métricas reales.
- [ ] GATE-07: Pytest, Vitest, Playwright, contratos, seguridad, backup/restore, CI/CD, Compose, GHCR según acuerdo y clon limpio.
- [ ] GATE-08: ocho indicadores evaluados; resultados reales, denominadores y limitaciones; aceptación y demo ensayada.
- [ ] Matriz: MOD-01–12 y RF-001–033 implementados y verificados; RNF-001–018 y RN-001–020/R01–R08/C01–C07 trazados y evaluados.
- [ ] 20 expedientes sintéticos o muestra menor explícitamente justificada; pruebas exitosas y alternativas documentadas.
- [ ] No se han introducido secretos, documentos reales ni datos sensibles en Git, logs, métricas o prompts.
- [ ] Los mocks se distinguen de integraciones reales; evidencia por proveedor.
- [ ] Documentación as-built, README, contratos, ADR, runbook, handoffs y changelog actualizados.
- [ ] Rúbrica: problema/objetivos, tecnologías articuladas, prototipo, contenedores/CI, IA/prompts, interfaz, informe, presentación e innovación documentados sin prometer nota.
- [ ] P2 y exclusiones no condicionan liberación; no se han incorporado funcionalidades fuera del alcance sin ADR.
- [ ] Aprobación humana de release, tag `v1.0.0` y commit exacto; si no se cumplen gates, entregar candidato parcial con limitaciones.

**Siguiente unidad:** IMP-001 y, en paralelo, IMP-003. No se generan prompts individuales ni código fuente en este documento. La versión definitiva del roadmap queda condicionada al cierre explícito de D01–D11; el documento de origen permanece intacto.
