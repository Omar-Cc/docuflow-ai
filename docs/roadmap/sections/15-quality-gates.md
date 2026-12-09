## 15. Quality Gates

| Gate | Componentes terminados | Pruebas y aprobación obligatoria | Evidencia | Bloqueo / continuación |
|---|---|---|---|---|
| GATE-00 | 001–003 | ADR críticos y contratos revisados, preflight de cada dependencia externa; licencia revisada | Baseline, OpenAPI, esquema, registro preflight | Contrato/decisión sin cerrar bloquea dependiente; si proveedor no disponible, solo trabajo aislado por mock, no aprobación completa |
| GATE-01 | 004–007 | Clon limpio, migración inicial, health, build y CI real | SHA, logs, compose config y servicios arriba | Build/CI roto o secretos versionados bloquea integración |
| GATE-02 | 008–012 | Login por rol, borrador DF-01 y DF-02, original accesible solo autorizado, archivos inválidos rechazados | TC-01–05, evidencia navegador y Pytest | Acceso cruzado o pérdida de originales bloquea IA |
| GATE-03 | 013–018 | Presentación/reintento durable, extracción real digital/escaneada, validación ambos trámites, esquema y evidencia, faltantes e inconsistencias | TC-06–12, registros IA real y reglas unitarias | Solo mocks, datos inventados aceptados, falta de regla bloqueante o trabajo perdido bloquean decisión |
| GATE-04 | 019–020 | Corrección, observar/subsanar, aprobar/rechazar; concurrencia y auditoría, rechazo aprobación inválida | TC-13–15, historia y transacciones | IA decide, validación vieja o estados corruptos bloquean automatización |
| GATE-05 | 021–026 | UiPath real ambos tipos, idempotencia ante callback perdido, tres n8n/SMTP reales, fallo de correo independiente | TC-16–20, código legacy, ejecución robot, n8n, SMTP | Robot simulado, SMTP no aceptado, duplicados o callbacks inseguros bloquean release |
| GATE-06 | 027–030 | RF-029–033, permisos admin, dashboards negocio y Grafana con series de actividad | TC-21–22, targets UP, capturas y conciliación con DB | P1 sin implementar, datos inventados o fuga de PII bloquean release |
| GATE-07 | 031–033 | Suite crítica verde, reinicios y restore, escaneo, clon limpio, CI/CD y GHCR según plan | TC-23–24, informes tests/Trivy, pipeline y runbook | Vulnerabilidad crítica no tratada, prueba crítica fallida o release irreproducible impiden tag |
| GATE-08 | 034–035 | Ocho indicadores evaluados, alcance P0/P1 trazado, demo real ensayada, aceptación de equipo | Resultados crudos, matriz completa, evidencias y acta | Metas incumplidas se reportan; desviación de criterio aprobado requiere aceptación explícita. Si falta integración obligatoria, entregar candidato parcial sin tag final |

El responsable humano y el revisor técnico aceptan cada gate. Riesgos residuales deben estar documentados, con responsable y mitigación; nunca permitir que riesgo crítico abierto sea simplemente etiquetado como aceptado sin resolución. Si GHCR no está habilitado, Docker + CI automatizada puede seguir siendo demostrable según rúbrica, pero la desviación del stack acordado requiere aprobación y documentación; no declarar publicación inexistente.

