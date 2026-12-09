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
