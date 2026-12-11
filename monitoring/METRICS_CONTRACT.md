# Contrato de Métricas Prometheus ↔ Grafana (Coordinación AGY-01 / AGY-02)

Este documento alinea los nombres de métricas y etiquetas de baja cardinalidad entre el backend (`AGY-01`, `IMP-029`, integrado en `main`) y los dashboards aprovisionados de Grafana (`AGY-02`, `IMP-030`).

## 1. Métricas del Backend (`GET /metrics` — `backend/app/core/metrics.py`)

| Métrica | Tipo | Etiquetas permitidas | Dashboard consumidor |
|---|---|---|---|
| `docuflow_http_requests_total` | Counter | `method`, `route`, `status_class` | 01 Infraestructura, 02 Contenedores/Servicios |
| `docuflow_http_request_duration_seconds` | Histogram | `method`, `route` | 01 Infraestructura, 02 Contenedores/Servicios |
| `docuflow_db_transactions_total` | Counter | `outcome` (`committed`, `rolled_back`) | 01 Infraestructura, 03 Aplicación/IA |
| `docuflow_audit_events_total` | Counter | `actor_kind`, `outcome` | 03 Aplicación/IA |
| `docuflow_ai_jobs_total` | Counter | `status`, `procedure_code` | 03 Aplicación/IA |
| `docuflow_ai_processing_duration_seconds` | Histogram | `procedure_code` | 03 Aplicación/IA |
| `docuflow_ai_tokens_total` | Counter | `kind` (`prompt`, `output`, `thought`) | 03 Aplicación/IA |
| `docuflow_validation_results_total` | Counter | `procedure_code`, `rule_id`, `outcome`, `severity` | 03 Aplicación/IA |
| `docuflow_rpa_jobs_total` | Counter | `status`, `mode` (`REGISTER`, `RECONCILE`) | Disponible para resultados RPA confirmados |
| `docuflow_notifications_total` | Counter | `workflow`, `status` (`ACCEPTED`, `FAILED`, `UNCERTAIN`) | 03 Aplicación/IA |
| `docuflow_expedients_by_state` | Gauge (SQLite) | `state`, `procedure_code` | 03 Aplicación/IA |
| `docuflow_processing_jobs_by_status` | Gauge (SQLite) | `status` (`QUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED`) | Reconciliado en `/metrics` |
| `docuflow_rpa_jobs_by_status` | Gauge (SQLite) | `status` (`PENDING`, `RUNNING`, `SUCCEEDED`, `FAILED`, `UNCERTAIN`) | 03 Aplicación/IA |
| `docuflow_notifications_by_status` | Gauge (SQLite) | `workflow`, `status` | Reconciliado en `/metrics` |
| `docuflow_outbox_by_state` | Gauge (SQLite) | `state` (`READY`, `LEASED`, `DISPATCHED`, `HELD`) | Reconciliado en `/metrics` |

## 2. Métricas estándar de infraestructura y servicios (activas con `--profile full`)

| Origen | Métricas consumidas | Dashboard consumidor |
|---|---|---|
| Prometheus | `up`, `scrape_duration_seconds`, `scrape_samples_scraped`, `prometheus_tsdb_head_series`, `go_memstats_alloc_bytes` | 01 Infraestructura, 02 Contenedores/Servicios |
| n8n (`N8N_METRICS=true`, prefijo real `n8n_*` en v1.88.0) | `up{job="docuflow-n8n"}`, `n8n_process_resident_memory_bytes{job="docuflow-n8n"}`, `n8n_nodejs_eventloop_lag_seconds{job="docuflow-n8n"}`, `n8n_process_cpu_seconds_total{job="docuflow-n8n"}`, `n8n_active_workflow_count` | 02 Contenedores/Servicios |

**Restricción de seguridad:** prohibido incluir etiquetas con `expedient_id`, `user_id`, `email`, `ruc`, `correlation_id` o contenido documental.
