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

