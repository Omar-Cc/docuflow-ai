# Grafana — Dashboards Aprovisionados (`IMP-030`)

- **Acceso local (loopback-only):** `http://127.0.0.1:3001` (credenciales `GF_SECURITY_ADMIN_USER` / `GF_SECURITY_ADMIN_PASSWORD` desde `.env` local, fuera de Git).
- **Datasource aprovisionado:** `Prometheus` (`uid: docuflow-prometheus`, `http://prometheus:9090`).
- **Dashboards aprovisionados automáticamente en carpeta `DocuFlow AI`:**
  1. `dashboards/01-infrastructure-devops.json` — Infraestructura y DevOps (`up`, scrape, TSDB, memoria Prometheus, HTTP p95/tasa, SQLite).
  2. `dashboards/02-containers-services.json` — Contenedores y Servicios (estado de servicios `backend`/`n8n`/`prometheus`, HTTP por ruta, p95 por ruta, memoria RSS y event loop de `n8n`).
  3. `dashboards/03-application-ai-automation.json` — Aplicación, IA y Automatizaciones (auditoría RN-020, transacciones SQLite y paneles coordinados para métricas `IMP-029` con estado honesto `Sin datos` cuando aún no hay series emitidas).

## Inicio rápido

```powershell
# Levantar stack completo (backend + frontend + n8n + prometheus + grafana)
docker compose --profile full up --build -d

# Solo observabilidad + servicios base
docker compose --profile observability up -d
```
