# Índice operativo del roadmap

> Índice auxiliar generado a partir del original. No contiene decisiones nuevas ni reemplaza la fuente. Las fichas y secciones son extractos literales; la numeración § se refiere al documento íntegro.

## Fuentes y control de integridad

- [Roadmap íntegro](master-development-roadmap.md) — propuesta pendiente de aprobación.
- [Especificación adjunta](../source/Info%20del%20proyecto.docx) — original Word, incluidas figuras.
- [Manifiesto](manifest.json) — orden, rangos de líneas y SHA-256 de cada fragmento.
- Desde la raíz: `python scripts/verify_roadmap.py` (Python 3, sin dependencias externas).

## Secciones compartidas

| Referencia original | Fragmento | Líneas |
|---|---|---|
| Preámbulo | [00-preambulo.md](sections/00-preambulo.md) | 1–9 |
| 1. Resumen ejecutivo | [01-resumen-ejecutivo.md](sections/01-resumen-ejecutivo.md) | 10–19 |
| 2. Auditoría técnica de la especificación | [02-auditoria-tecnica.md](sections/02-auditoria-tecnica.md) | 20–46 |
| 3. Decisiones pendientes y recomendaciones | [03-decisiones-pendientes.md](sections/03-decisiones-pendientes.md) | 47–84 |
| 4. Principios y restricciones | [04-principios-restricciones.md](sections/04-principios-restricciones.md) | 85–96 |
| 5. Mapa general del roadmap | [05-mapa-general.md](sections/05-mapa-general.md) | 97–110 |
| 6. Diagrama Mermaid del flujo maestro | [06-diagrama-flujo.md](sections/06-diagrama-flujo.md) | 111–138 |
| 7. Estructura detallada de fases y bloques | [07-fases-bloques.md](sections/07-fases-bloques.md) | 139–214 |
| 8. Catálogo completo de unidades de implementación | [08-catalogo-introduccion.md](sections/08-catalogo-introduccion.md) | 215–218 |
| 9. Grafo de dependencias | [09-grafo-dependencias.md](sections/09-grafo-dependencias.md) | 1095–1235 |
| 10. Ruta crítica | [10-ruta-critica.md](sections/10-ruta-critica.md) | 1236–1247 |
| 11. Estrategia de desarrollo paralelo | [11-desarrollo-paralelo.md](sections/11-desarrollo-paralelo.md) | 1248–1264 |
| 12. Distribución entre agentes | [12-distribucion-agentes.md](sections/12-distribucion-agentes.md) | 1265–1275 |
| 13. Estrategia Git y gestión del repositorio | [13-estrategia-git.md](sections/13-estrategia-git.md) | 1276–1279 |
| 14. Gestión del contexto entre prompts | [14-gestion-contexto.md](sections/14-gestion-contexto.md) | 1280–1315 |
| 15. Quality Gates | [15-quality-gates.md](sections/15-quality-gates.md) | 1316–1331 |
| 16. Hitos y entregas incrementales | [16-hitos.md](sections/16-hitos.md) | 1332–1345 |
| 17. Matriz de trazabilidad | [17-matriz-trazabilidad.md](sections/17-matriz-trazabilidad.md) | 1346–1489 |
| 18. Estrategia de pruebas E2E | [18-pruebas-e2e.md](sections/18-pruebas-e2e.md) | 1490–1537 |
| 19. Plan de evaluación de indicadores | [19-evaluacion-indicadores.md](sections/19-evaluacion-indicadores.md) | 1538–1583 |
| 20. Registro de riesgos técnicos | [20-registro-riesgos.md](sections/20-registro-riesgos.md) | 1584–1606 |
| 21. Orden definitivo de generación y ejecución de prompts | [21-orden-prompts.md](sections/21-orden-prompts.md) | 1607–1649 |
| 22. Checklist de finalización del MVP | [22-checklist-mvp.md](sections/22-checklist-mvp.md) | 1650–1672 |

## Unidades por fase

Consulta §9, §15, §17 y §21 además de la ficha activa. El orden de esta lista no sustituye las dependencias ni los gates.

### PH-00 — Project Definition

- [IMP-001](units/PH-00/IMP-001.md) — Consolidación del alcance y ADR bloqueantes
- [IMP-002](units/PH-00/IMP-002.md) — Contratos de dominio, datos e integración
- [IMP-003](units/PH-00/IMP-003.md) — Preflight de entorno y credenciales

### PH-01 — Engineering Foundation

- [IMP-004](units/PH-01/IMP-004.md) — Repositorio, estándares y contexto persistente
- [IMP-005](units/PH-01/IMP-005.md) — Fundamentos FastAPI, persistencia y auditoría
- [IMP-006](units/PH-01/IMP-006.md) — Fundamentos frontend y Design System
- [IMP-007](units/PH-01/IMP-007.md) — Compose y CI desde el primer incremento

### PH-02 — Identity & Document Intake

- [IMP-008](units/PH-02/IMP-008.md) — Autenticación y autorización de backend
- [IMP-009](units/PH-02/IMP-009.md) — Interfaz de autenticación y espacios por rol
- [IMP-010](units/PH-02/IMP-010.md) — Catálogo DF-01/DF-02 y expedientes en borrador
- [IMP-011](units/PH-02/IMP-011.md) — Custodia documental, versiones y acceso seguro
- [IMP-012](units/PH-02/IMP-012.md) — Interfaz de ingreso de expedientes y documentos

### PH-03 — Intelligent Document Processing

- [IMP-013](units/PH-03/IMP-013.md) — Presentación, trabajos IA persistentes y recuperación
- [IMP-014](units/PH-03/IMP-014.md) — Gemini, extracción híbrida y prompts versionados
- [IMP-015](units/PH-03/IMP-015.md) — Motor determinista DF-01 — Reembolsos
- [IMP-016](units/PH-03/IMP-016.md) — Motor determinista DF-02 — Adquisiciones
- [IMP-017](units/PH-03/IMP-017.md) — Orquestación de validaciones, observaciones y progreso
- [IMP-018](units/PH-03/IMP-018.md) — Centro de revisión documental — interfaz de análisis

### PH-04 — Human Review & Workflow

- [IMP-019](units/PH-04/IMP-019.md) — Corrección humana, decisión y subsanación en backend
- [IMP-020](units/PH-04/IMP-020.md) — Interfaz de decisión, subsanación e historial

### PH-05 — Business Automation

- [IMP-021](units/PH-05/IMP-021.md) — Portal legacy independiente
- [IMP-022](units/PH-05/IMP-022.md) — Cola RPA, claim, resultado y reintento
- [IMP-023](units/PH-05/IMP-023.md) — UiPath Attended Robot y reconciliación real
- [IMP-024](units/PH-05/IMP-024.md) — Despacho durable de notificaciones
- [IMP-025](units/PH-05/IMP-025.md) — n8n y notificaciones SMTP reales
- [IMP-026](units/PH-05/IMP-026.md) — Centro de automatización y notificaciones en interfaz

### PH-06 — Insights & Observability

- [IMP-027](units/PH-06/IMP-027.md) — Administración de usuarios y asignaciones
- [IMP-028](units/PH-06/IMP-028.md) — Dashboard de negocio y filtros
- [IMP-029](units/PH-06/IMP-029.md) — Instrumentación Prometheus y reconciliación de métricas
- [IMP-030](units/PH-06/IMP-030.md) — Grafana y dashboards aprovisionados

### PH-07 — System Validation & Hardening

- [IMP-031](units/PH-07/IMP-031.md) — Hardening y recuperación del sistema
- [IMP-032](units/PH-07/IMP-032.md) — Suite integral E2E y matriz de pruebas
- [IMP-033](units/PH-07/IMP-033.md) — Despliegue reproducible, CI/CD y GHCR

### PH-08 — Release & Academic Delivery

- [IMP-034](units/PH-08/IMP-034.md) — Evaluación experimental de indicadores
- [IMP-035](units/PH-08/IMP-035.md) — Liberación MVP, documentación y demostración
