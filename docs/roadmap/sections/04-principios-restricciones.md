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

