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

