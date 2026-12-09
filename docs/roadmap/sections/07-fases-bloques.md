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


