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

