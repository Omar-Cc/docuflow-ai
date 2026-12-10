# Despliegue local, Dockerfiles y Docker Compose (`IMP-007` / `IMP-033`)

Este directorio contiene los artefactos reproducibles de contenedorización y operación local de **DocuFlow AI** junto con el archivo [compose.yaml](../compose.yaml) en la raíz del repositorio.

## 1. Estructura real de despliegue (`IMP-007`)

```text
compose.yaml                                  # Stack base Compose (backend + frontend en loopback)
.dockerignore                                 # Exclusión global de secretos, caches y artefactos locales
deploy/
  README.md                                   # Esta guía operativa
  docker/
    backend.Dockerfile                        # Imagen multietapa Python 3.13 + uv (--locked --no-dev) + D10 notices
    backend.Dockerfile.dockerignore           # Allow-list estricto de contexto para backend
    backend-entrypoint.sh                     # Migración controlada Alembic + Uvicorn single-process (D08)
    frontend.Dockerfile                       # Imagen multietapa Node 24/pnpm + Nginx unprivileged (uid 101)
    frontend.Dockerfile.dockerignore          # Allow-list estricto de contexto para frontend
    frontend-nginx.conf                       # SPA fallback, worker .mjs, /config.js público, /nginx-health
    frontend-entrypoint.sh                    # Genera /config.js público (API_PUBLIC_BASE_URL) y arranca Nginx
```

## 2. Servicios implementados vs. servicios futuros

| Servicio | Estado en `IMP-007` | Puerto host (loopback) | Persistencia / Red | Unidad de activación |
|---|---|---|---|---|
| `backend` | **Implementado** | `127.0.0.1:8000` → `8000` | Volúmenes `docuflow_sqlite_data` (`/data/db`) y `docuflow_documents_data` (`/data/documents`); red `docuflow_internal` | `IMP-005` + `IMP-007` |
| `frontend` | **Implementado** | `127.0.0.1:3000` → `8080` | Sin volumen; estático Nginx + `/config.js` público en `/tmp/docuflow-runtime`; red `docuflow_internal` | `IMP-006` + `IMP-007` |
| `legacy-portal` | Pendiente *(no simulado)* | Reservado `127.0.0.1:8081` | Volumen propio futuro (`docuflow_legacy_data`) | `IMP-021` |
| `n8n` | Pendiente *(no simulado)* | Reservado `127.0.0.1:5678` | Volumen propio futuro (`docuflow_n8n_data`); consumidor exclusivo de `RESEND_API_KEY` (D16) | `IMP-025` |
| `prometheus` | Pendiente *(no simulado)* | Reservado `127.0.0.1:9090` | Perfil futuro `observability` | `IMP-029` |
| `grafana` | Pendiente *(no simulado)* | Reservado `127.0.0.1:3001` | Perfil futuro `observability` | `IMP-030` |
| **UiPath Attended** | **Host Windows nativo** | N/A *(fuera de Docker)* | Se ejecuta únicamente en el host Windows (`INT/E2E`) contra `http://127.0.0.1:8000` y futuro `http://127.0.0.1:8081` | `IMP-023` |

## 3. Reglas de red y configuración segura

- **Navegador vs. red interna de Compose:** el navegador en el host accede al frontend en `http://127.0.0.1:3000` (o `http://localhost:3000`) y consume el backend mediante `API_PUBLIC_BASE_URL=http://127.0.0.1:8000`. Nunca configurar `http://backend:8000` para el navegador.
- **Contenedor a contenedor:** ningún contenedor usa `localhost`/`127.0.0.1` para alcanzar a otro servicio. Por ejemplo, el backend usa `N8N_WEBHOOK_URL=http://n8n:5678/webhook/docuflow-notifications` dentro de `docuflow_internal`.
- **Aislamiento de secretos:**
  - `.env` nunca entra en el contexto de build Docker ni en Git.
  - `compose.yaml` inyecta únicamente las variables requeridas por cada servicio (nunca `env_file: .env` global).
  - `RESEND_API_KEY` queda estrictamente fuera de `backend` y `frontend` (reservada al futuro servicio `n8n` en `IMP-025`).
  - `frontend` recibe únicamente `API_PUBLIC_BASE_URL` (parámetro público validado).
- **Validación segura sin exponer secretos:** usar siempre `docker compose --env-file .env.example config` o `docker compose config --no-interpolate`.

## 4. Comandos locales básicos

```powershell
# Validar sintaxis y resolución de Compose sin imprimir secretos reales de .env
docker compose --env-file .env.example config

# Construir y levantar backend + frontend (cerrar antes programas innecesarios si hay RAM ajustada)
docker compose up --build -d

# Verificar estado de salud
docker compose ps

# Comprobar endpoints de integración
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-WebRequest http://127.0.0.1:3000/nginx-health -UseBasicParsing

# Detener conservando volúmenes persistentes (NO usar -v para preservar SQLite y custodia)
docker compose down
```

## 5. Obligaciones D10 (`PyMuPDF`) y GHCR

- La imagen de `backend` copia explícitamente `THIRD_PARTY_NOTICES.md` (`/app/THIRD_PARTY_NOTICES.md`) y `backend/licenses/` (`/app/backend/licenses/`).
- Durante `IMP-007` **no se publican imágenes en GHCR**. La publicación definitiva con `GITHUB_TOKEN` (`packages: write`) y verificación final de obligaciones D10 corresponde a `IMP-033`.
