## 6. Diagrama Mermaid del flujo maestro

```mermaid
flowchart TD
 A[PH-00 Alcance, contratos y preflight] --> G0{GATE-00}
 G0 --> B[PH-01 Repositorio, backend, frontend y CI]
 B --> G1{GATE-01}
 G1 --> C[PH-02 Identidad y recepción]
 C --> G2{GATE-02}
 G2 --> D[PH-03 IA, validaciones y análisis]
 D --> G3{GATE-03}
 G3 --> E[PH-04 Evaluación y subsanación]
 E --> G4{GATE-04}
 G4 --> F[PH-05 RPA y n8n SMTP]
 B --> L[Portal legacy - construcción anticipada]
 L --> F
 F --> G5{GATE-05}
 G5 --> H[PH-06 Dashboard, administración y Grafana]
 H --> G6{GATE-06}
 G6 --> I[PH-07 Hardening, E2E y despliegue]
 I --> G7{GATE-07}
 G7 --> J[PH-08 Indicadores y entrega]
 J --> G8{GATE-08}
 G8 --> R[MVP 1.0 validado]
```

Un gate bloquea **aceptar** una fase y activar dependencias no sustituidas por contratos. No prohíbe construir anticipadamente un componente independiente, como el portal, siempre que su contrato esté congelado; esa rama no cuenta como integrada hasta su gate. El preflight puede iniciarse sin esperar aprobación de todos los ADR; no se habilitan datos reales ni se declaran integraciones exitosas por adelantado.

