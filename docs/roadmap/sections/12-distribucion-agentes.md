## 12. Distribución entre agentes

| Responsable | Ownership principal | No debe cambiar sin revisión |
|---|---|---|
| Codex | `backend/`, migraciones, `monitoring/`, Compose, CI, contracts con aprobación; integraciones REST y seguridad | Contratos congelados, módulos UI propiedad de Antigravity, workflow UiPath sin operador |
| Antigravity | `frontend/`, `integrations/legacy/`, pruebas navegador y UX; diseño SaaS, revisión y dashboards UI | Modelo de datos, reglas de negocio, auth servidor, contratos sin ADR |
| Equipo humano | Cuenta GitHub, permisos, credenciales, licencia, Studio/Robot Windows, n8n UI, envío SMTP autorizado, aprobación ADR, mediciones y demo | No compartir secretos con agentes ni cambiar manualmente estados para simular éxito |
| ChatGPT | Apoyo a análisis, documentación, revisión de prompts futuros y trazabilidad | No asumir ejecución de código o validación de servicios |

Para tareas de integración, el dueño del contrato revisa PR del consumidor. Agentes trabajan con clones/worktrees separados, no se presume acceso a mismo host, navegador, credenciales o capacidades. Los trabajos UiPath se entregan como proyecto exportable y guía reproducible, con prueba real de una persona; nunca se acredita solo por XAML generado.

