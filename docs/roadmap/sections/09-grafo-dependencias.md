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

