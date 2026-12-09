## 11. Estrategia de desarrollo paralelo

| Ventana lógica | Codex / backend | Antigravity / frontend | Trabajo humano | Punto de integración |
|---|---|---|---|---|
| Inicio | 001–002: baseline y contratos | Revisión UX y contratos sin cambiar fuente | 003 credenciales y licencias | GATE-00 |
| Fundación | 004/005/007 | 006 tras repo | Clonar en Windows y validar puertos | GATE-01 |
| Recepción | 008/010/011 | 009 y 012 (mocks de contrato hasta API) | Preparar fixtures | GATE-02 |
| IA | 013/014/015/016/017 | 018: centro revisión, portal 021 si contrato estable | Validar muestras Gemini | GATE-03 |
| Decisión | 019 | 020; portal si pendiente | Revisar permisos y reglas | GATE-04 |
| Automatización | 022/024 | 026; 021 si pendiente | 023 UiPath; 025 n8n y SMTP | GATE-05 |
| Indicadores | 027/028 backend; 029/030 | 027/028 UI en PR separado por contrato | Evidencias de dashboard | GATE-06 |
| Cierre | 031/033 y soporte 032 | 032 E2E navegador y correcciones | 034/035: medición y entrega | GATE-07/08 |

Las unidades 027 y 028 admiten una única implementación full-stack por Codex si no hay capacidad de dividir ownership; si se separan, el contrato se aprueba antes y se integran dos PR dentro de la misma unidad. El resto de las unidades tiene un agente líder, con intervención humana donde se especifica. Las ejecuciones por mocks no desbloquean un gate de integración real.

**Plan de dos días condicionado:** si los preflights son satisfactorios y trabajan dos personas en paralelo, objetivo día 1: gates 00–04 y portal preparado; objetivo día 2: gates 05–08. No se asignan horas ficticias por prompt: al finalizar cada gate se reestima con duración observada y bloqueos reales. Si no se alcanza el flujo P0, priorizar 023/025 frente a extras; los P1 siguen pendientes y el informe debe declarar alcance parcial. No añadir horas nocturnas ni prometer ejecución simultánea de agentes en el mismo directorio.

