# Prometheus — Observabilidad (`IMP-029` / `IMP-030`)

- **Configuración:** `monitoring/prometheus/prometheus.yml` y `monitoring/prometheus/alerts.yml`.
- **Targets configurados (red interna `docuflow_monitoring`, sin exposición pública):**
  - `prometheus` (`127.0.0.1:9090/metrics`)
  - `docuflow-backend` (`backend:8000/metrics` — se activará en `UP` cuando AGY-01 exponga `GET /metrics` en `IMP-029`)
  - `docuflow-n8n` (`n8n:5678/metrics` — activo cuando se levanta con `--profile full` o `--profile automation`)
- **Privacidad (RN-020 / `authorization-matrix.md`):** cero etiquetas PII, sin IDs de expediente ni secretos.
- **Coordinación con AGY-01:** consultar [METRICS_CONTRACT.md](../METRICS_CONTRACT.md).
