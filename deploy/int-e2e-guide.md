# Procedimiento Ejecutable para Entorno `INT/E2E` (`IMP-007`)

Guía paso a paso para ejecutar y verificar el stack integrado **DocuFlow AI (`backend` + `frontend`)** en el equipo `INT/E2E` (segunda integrante) sin exponer secretos ni modificar la configuración de Windows, WSL o Docker Desktop.

> **Regla obligatoria sobre RAM (`ENV2-02` — decisión definitiva del responsable):**
> Se conserva el registro histórico `ENV2-02 = FAIL` (`0.80 GB` libres en la captura de preflight) como riesgo operativo no bloqueante aceptado.
> - **NO** crear ni modificar `.wslconfig`.
> - **NO** modificar límites de memoria ni ajustes de Docker Desktop.
> - **NO** modificar configuraciones de Windows ni instalar herramientas de optimización de memoria.
> - **Estrategia única autorizada:** cerrar manualmente programas innecesarios (navegadores con muchas pestañas, aplicaciones de oficina, clientes pesados, etc.) **antes** de iniciar Docker Desktop y levantar el stack.

---

## 1. Requisitos previos y clonación segura (`ENV2-03`)

No se requiere GitHub CLI (`gh`). Basta con **Git** (`git >= 2.47`) y un mecanismo autorizado de autenticación (Git Credential Manager con cuenta GitHub invitada al repositorio privado o llave SSH autorizada).

1. Confirmar que el responsable ya otorgó acceso de colaboradora al repositorio privado `Omar-Cc/docuflow-ai`.
2. Elegir una ruta local **fuera de OneDrive** (recomendado: `C:\Proyectos\docuflow-ai` para evitar bloqueos de sincronización sobre contenedores o archivos locales).
3. Clonar y situarse en la rama de integración autorizada (o `main` una vez aprobado el PR):

```powershell
New-Item -ItemType Directory -Path C:\Proyectos -Force | Out-Null
Set-Location C:\Proyectos
git clone https://github.com/Omar-Cc/docuflow-ai.git
Set-Location C:\Proyectos\docuflow-ai

# Si el PR de IMP-007 aún está en revisión, cambiar a la rama de integración:
git checkout feat/imp-007-compose-ci
git status
```

---

## 2. Confirmación rápida de WSL y memoria libre (`ENV2-05` / `ENV2-02`)

Antes de iniciar Docker Desktop, cerrar manualmente programas innecesarios y registrar de forma sanitizada el estado actual:

```powershell
# Confirmar versión WSL (ENV2-05)
wsl --status
wsl -l -v

# Consultar memoria libre actual (solo lectura, sin modificar sistema)
Get-CimInstance Win32_OperatingSystem | Select-Object `
  @{Name='TotalRAM_GB';Expression={[math]::Round($_.TotalVisibleMemorySize/1MB,2)}}, `
  @{Name='FreeRAM_GB';Expression={[math]::Round($_.FreePhysicalMemory/1MB,2)}}
```

---

## 3. Configuración local segura de `.env` (`ENV2-09`)

Para validar `IMP-007` (integración de fundación `backend` + `frontend`, salud, CORS, SPA y persistencia SQLite) **no se requieren claves de Gemini, Resend ni UiPath**.

```powershell
# Crear .env local solo si no existe (excluido de Git y Docker build context)
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}

# Verificar que Git ignora .env (debe imprimir ".env")
git check-ignore -v .env
```

**Reglas estrictas para `.env`:**
- **Nunca** subir `.env` a Git ni compartir su contenido en capturas, chats o reportes.
- **No** llenar `GEMINI_API_KEY` ni `RESEND_API_KEY` para la prueba de `IMP-007`.
- Verificar que en `.env` las rutas y orígenes mantengan sus valores base:
  - `APP_ENV=local`
  - `APP_DEBUG=false`
  - `APP_TIMEZONE=America/Lima`
  - `API_PUBLIC_BASE_URL=http://127.0.0.1:8000`
  - `API_ALLOWED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:3000,http://localhost:3000`

---

## 4. Validación de Docker Compose sin imprimir secretos

Iniciar **Docker Desktop** y esperar a que el motor Linux esté activo (`docker info` responde sin error).

```powershell
# Validar compose.yaml usando .env.example (NUNCA imprime secretos reales de .env)
docker compose --env-file .env.example config --quiet
Write-Output "COMPOSE_CONFIG_EXIT=$LASTEXITCODE"
```

---

## 5. Build y arranque del stack (`backend` + `frontend`)

```powershell
# Construir imágenes y levantar contenedores en segundo plano esperando estado healthy
docker compose up --build -d --wait

# Verificar estado y puertos publicados (solo 127.0.0.1:8000 y 127.0.0.1:3000)
docker compose ps
```

Resultados esperados en `docker compose ps`:
- `backend`: `Up ... (healthy)` en `127.0.0.1:8000->8000/tcp`
- `frontend`: `Up ... (healthy)` en `127.0.0.1:3000->8080/tcp`

---

## 6. Verificación de salud, CORS, frontend SPA y persistencia SQLite

### Opción A — Verificador automático Python (si Python 3 está disponible)

```powershell
python scripts/verify_integration_smoke.py `
  --backend-url http://127.0.0.1:8000 `
  --frontend-url http://127.0.0.1:3000 `
  --allowed-origin http://127.0.0.1:3000 `
  --expect-nginx
```

### Opción B — Comprobación directa con PowerShell (sin depender de Python en host)

```powershell
# 1. Backend GET /health (esperado: 200 y {"status":"ok"})
$h = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" `
  -Headers @{"Origin"="http://127.0.0.1:3000"; "X-Correlation-Id"="00000000-0000-4000-8000-000000000707"} `
  -UseBasicParsing
Write-Output "HEALTH_STATUS=$($h.StatusCode) BODY=$($h.Content) ACAO=$($h.Headers['Access-Control-Allow-Origin'])"

# 2. Frontend Nginx health y /config.js público
(Invoke-WebRequest -Uri "http://127.0.0.1:3000/nginx-health" -UseBasicParsing).Content
(Invoke-WebRequest -Uri "http://127.0.0.1:3000/config.js" -UseBasicParsing).Content

# 3. Rutas SPA de producción (esperado: 200 en todas; detalle del fixture EXP-SINT-0002 resuelto por UUID)
foreach ($route in @("/", "/expedients", "/design-system", "/expedients/00000000-0000-4000-8000-000000000102")) {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:3000$route" -UseBasicParsing
    Write-Output "SPA $route -> HTTP $($r.StatusCode)"
}
```

### Comprobación visual en Chrome (`http://127.0.0.1:3000`)

1. Abrir Google Chrome en `http://127.0.0.1:3000`.
2. Abrir DevTools (`F12` → pestaña **Console** y pestaña **Network**).
3. Navegar por `/`, `/expedients`, `/expedients/00000000-0000-4000-8000-000000000102` (fixture de `EXP-SINT-0002`; notar que un identificador no UUID como `/expedients/EXP-SINT-0002` retorna fallback SPA HTTP `200` y renderiza el 404 uniforme contractual de aplicación) y `/design-system` y verificar:
   - Renderizado correcto del Design System *Archival Precision* (notar que las vistas de negocio muestran el banner `MOCK / DESARROLLO` propio de PH-01).
   - **0 errores de consola** y **0 errores de carga del PDF worker local** (`pdf.worker.min-*.mjs`).
4. En la consola de DevTools ejecutar una llamada real hacia FastAPI para comprobar CORS desde el navegador:
   ```js
   fetch("http://127.0.0.1:8000/health").then(r => r.json()).then(console.log)
   ```
   Resultado esperado: `{status: "ok"}` sin errores de CORS.

### Comprobación de persistencia SQLite tras reinicio controlado

```powershell
# Verificar 22 tablas y revisión Alembic antes del reinicio
docker compose exec -T backend python -c "import sqlite3; c=sqlite3.connect('/data/db/docuflow.db'); print('tables=', len([r[0] for r in c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\") if not r[0].startswith('sqlite_') and r[0]!='alembic_version']), 'alembic=', c.execute('SELECT version_num FROM alembic_version').fetchone()[0])"

# Reinicio controlado del contenedor backend (conservando volumen docuflow_sqlite_data)
docker compose restart backend

# Esperar unos segundos y confirmar estado healthy + /health 200 + 22 tablas intactas
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

---

## 7. Cierre limpio conservando volúmenes

```powershell
# Detener servicios SIN eliminar volúmenes persistentes (NO usar -v)
docker compose down
```

---

## 8. Registro sanitizado de resultados

Entregar al responsable un resumen (texto o Markdown) **sin PII ni valores de `.env`** indicando:
1. Fecha y SHA verificado (`git rev-parse --short HEAD`).
2. Resultado de `wsl --status` / `wsl -l -v` (`ENV2-05`) y RAM libre observada al iniciar el stack (preservando el histórico `ENV2-02`).
3. Salida de `docker compose ps` (ambos contenedores `healthy`).
4. Resultado HTTP de `GET /health`, CORS desde Chrome, rutas SPA, ausencia de errores de consola y persistencia SQLite tras `docker compose restart backend`.
5. Confirmación de que `.env` no fue versionado y que no se modificaron `.wslconfig`, Docker Desktop ni Windows.
