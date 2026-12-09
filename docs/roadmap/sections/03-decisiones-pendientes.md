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

