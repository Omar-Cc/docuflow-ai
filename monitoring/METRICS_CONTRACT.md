# Contrato de Métricas Prometheus ↔ Grafana (Coordinación AGY-01 / AGY-02)

Este documento alinea los nombres de métricas y etiquetas de baja cardinalidad entre el backend (`AGY-01`, `IMP-029`) y los dashboards aprovisionados de Grafana (`AGY-02`, `IMP-030`).

## 1. Métricas ya declaradas en `backend/app/core/metrics.py`

| Métrica | Tipo | Etiquetas permitidas | Dashboard consumidor |
|---|---|---|---|
| `docuflow_http_requests_total` | Counter | `method`, `route`, `status_class` | 01 Infraestructura, 02 Contenedores/Servicios |
| `docuflow_http_request_duration_seconds` | Histogram | `method`, `route` | 01 Infraestructura, 02 Contenedores/Servicios |
| `docuflow_db_transactions_total` | Counter | `outcome` (`committed`, `rolled_back`) | 01 Infraestructura, 03 Aplicación/IA |
| `docuflow_audit_events_total` | Counter | `actor_kind`, `outcome` | 02 Contenedores/Servicios, 03 Aplicación/IA |

## 2. Métricas estándar de infraestructura y servicios (activas al levantar Compose)

| Origen | Métricas consumidas | Dashboard consumidor |
|---|---|---|
| Prometheus | `up`, `scrape_duration_seconds`, `scrape_samples_scraped`, `prometheus_tsdb_head_series`, `go_memstats_alloc_bytes` | 01 Infraestructura, 02 Contenedores/Servicios |
| n8n (`N8N_METRICS=true`) | `up{job="docuflow-n8n"}`, `process_resident_memory_bytes{job="docuflow-n8n"}`, `nodejs_eventloop_lag_seconds{job="docuflow-n8n"}`, `process_cpu_seconds_total{job="docuflow-n8n"}` | 02 Contenedores/Servicios, 03 Aplicación/IA |

## 3. Métricas propuestas a coordinar con AGY-01 en `IMP-029`

> Los paneles correspondientes en `03-application-ai-automation.json` muestran explícitamente `Sin datos (pendiente IMP-029)` mientras la métrica no esté expuesta en `GET /metrics`. Nunca se fabrican series.

| Métrica propuesta | Tipo | Etiquetas de baja cardinalidad |
|---|---|---|
| `docuflow_expedients_by_state` | Gauge | `state`, `procedure_code` |
| `docuflow_ai_jobs_total` | Counter | `status`, `procedure_code` |
| `docuflow_ai_processing_duration_seconds` | Histogram | `procedure_code` |
| `docuflow_rpa_jobs_total` | Counter | `status`, `mode` |
| `docuflow_notifications_total` | Counter | `workflow`, `status` |

**Restricción de seguridad:** prohibido incluir etiquetas con `expedient_id`, `user_id`, `email`, `ruc`, `correlation_id` o contenido documental.
