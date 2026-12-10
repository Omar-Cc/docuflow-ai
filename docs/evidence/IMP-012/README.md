# Evidencias E2E Reales — IMP-012 (Ingreso de Expedientes y Gestión Documental)

**Unidad:** `IMP-012 — Interfaz de ingreso de expedientes y documentos` (`PH-02-B03`)  
**Fecha de ejecución:** 2026-12-09 (`America/Lima`)  
**Agente:** `AGY-02 — Frontend & Integration`  
**Naturaleza de evidencia:** `real` (navegador Google Chrome headless + Vite dev server `:5178` + FastAPI Uvicorn `:8028` + SQLite temporal Alembic + almacenamiento documental local aislado, 100 % datos y archivos sintéticos, `0` secretos y `0` PII).

---

## 1. Procedimiento reproducible

### Requisitos previos

- Backend integrado (`IMP-008`, `IMP-010`, `IMP-011`) sincronizado con `uv sync --locked` (sin modificar `backend/`).
- Frontend sincronizado con `pnpm install --frozen-lockfile`.
- Sin copiar archivos `.env` reales; todas las variables se inyectan de forma efímera solo en la sesión de prueba.

### Pasos de ejecución local (PowerShell)

```powershell
# 1. Preparar directorios temporales aislados y variables efímeras sintéticas
$TempRoot = Join-Path $env:TEMP "docuflow_imp012_smoke"
$DbPath = Join-Path $TempRoot "docuflow.db"
$DocsPath = Join-Path $TempRoot "documents"
New-Item -ItemType Directory -Force -Path $DocsPath | Out-Null

# Terminal 1 — Backend FastAPI en loopback :8028 (sin editar backend/)
Set-Location backend
$env:DATABASE_PATH = $DbPath
$env:DOCUMENT_STORAGE_PATH = $DocsPath
$env:API_ALLOWED_ORIGINS = "http://127.0.0.1:5178,http://localhost:5178"
$env:JWT_SECRET_KEY = "<clave-sintetica-efimera-min-32-bytes>"
uv run alembic upgrade head
uv run python -m app.modules.identity.seed --prompt
uv run python -m app.modules.procedures.seed
uv run uvicorn app.main:get_asgi_app --factory --host 127.0.0.1 --port 8028

# Terminal 2 — Frontend React/Vite en loopback :5178
Set-Location frontend
$env:API_PUBLIC_BASE_URL = "http://127.0.0.1:8028"
pnpm dev --host 127.0.0.1 --port 5178 --strictPort
```

### Escenarios ejecutados en navegador real (21/21 PASS)

1. **Acceso sin sesión (`E2E-01`):** navegación directa a `/expedients` redirige a `/login`.
2. **Flujo DF-01 (`E2E-02`–`E2E-08`, `E2E-13`):**
   - Login real de `solicitante.sintetico` (`POST /api/v1/auth/login` + `GET /api/v1/auth/me`).
   - Consulta del catálogo real `GET /api/v1/procedures` (`DF-01 Reembolso de gastos` con 3 requisitos y `DF-02 Solicitud de adquisición` con 2 requisitos).
   - Creación de expediente `DF-01` (`POST /api/v1/expedients` con `Idempotency-Key`) → código generado por servidor `EXP-2026-000001` y navegación por UUID interno.
   - Carga multipart de PDF sintético (2 páginas) en `DOC-R01` (`If-Match: "v1"` → `ETag: "v2"`), actualización del checklist (`1 de 3 adjuntos`) y visualización autenticada con React-PDF (`GET /api/v1/documents/{id}/content`, `1 / 2`).
   - Carga de `DOC-R02` y `DOC-R03` (`3 de 3 adjuntos`).
   - Sustitución de `DOC-R01` con versión `v2` (PDF de 3 páginas) y verificación en **Versiones documentales** (`includeVersions=true`) conservando `v2 (Vigente)` y `v1 (Versión anterior)` intactas y consultables.
   - Salida mediante **Guardar borrador y volver** y recuperación real del borrador desde **Mis expedientes**.
3. **Flujo DF-02 (`E2E-14`–`E2E-15`):**
   - Selección de `Solicitud de adquisición`, creación (`EXP-2026-000002`), visualización de `DOC-C01` y `DOC-C02`.
   - Carga de PDF sintético (`DOC-C01`) e imagen PNG sintética (`DOC-C02`), inspección autenticada de la imagen PNG y recuperación del borrador en **Mis expedientes**.
4. **Escenarios negativos y seguridad (`E2E-09`–`E2E-12`, `E2E-16`–`E2E-17`):**
   - Archivo superior a `10,000,000` bytes rechazado preliminarmente.
   - PDF sintético de 11 páginas rechazado por verificación local PDF.js.
   - Archivo `.pdf` engañoso (texto plano) enviado al backend y rechazado autoritativamente con `HTTP 415 UNSUPPORTED_MEDIA`.
   - Conflicto real `HTTP 412 STALE_VERSION` provocado por actualización externa del expediente: recuperación automática del estado real y decisión explícita del usuario (sin reintento ciego).
   - Cierre de sesión verificando `localStorage.length === 0`, `sessionStorage.length === 0`, `document.cookie === ""` y `4/4` Blob URLs creados revocados (`allRevoked: true`).
   - Acceso de `administrador.sintetico` a `/expedients/new` bloqueado por `RoleGuard` y acceso al UUID del expediente ajeno del solicitante respondido con `HTTP 404` uniforme (*Expediente no disponible*).
5. **Persistencia tras reinicio controlado del backend (`E2E-18`–`E2E-21`):**
   - Detención de Uvicorn #1 y arranque limpio de Uvicorn #2 sobre la misma base SQLite y volumen documental temporal.
   - Re-login en navegador, verificación de `EXP-2026-000001` y `EXP-2026-000002` en **Mis expedientes**, recuperación de los `3 de 3` adjuntos y apertura autenticada del PDF `v2` (3 páginas) tras el reinicio.
   - Verificación de logs backend (`248` líneas con `0` contraseñas, `0` hashes `$argon2id$` y `0` JWT), `79` solicitudes HTTP reales (`0` llamadas a `/submit`, `/process`, `/review`, `/logout`), `0` errores de consola y `0` excepciones de página.
   - Finalización limpia de Chrome, Vite y Uvicorn y eliminación completa del directorio temporal (puertos `:8028`, `:5178` y `:9238` verificados sin procesos activos).

---

## 2. Inventario de capturas sanitizadas (`1366×900`, `overflowX: false`)

Todas las capturas fueron inspeccionadas visualmente confirmando ausencia de contraseñas, JWT, PII, identificadores internos (`IMP`/`ADR`/`RN`/`RF`) y desbordamientos horizontales:

| Archivo | Escenario acreditado |
|---|---|
| [01-catalogo-tramites.png](01-catalogo-tramites.png) | Catálogo real `GET /api/v1/procedures` mostrando `DF-01` (3 requisitos) y `DF-02` (2 requisitos). |
| [02-creacion-df01.png](02-creacion-df01.png) | Selección de `DF-01 — Reembolso de gastos` con resumen de checklist inicial. |
| [03-checklist-carga-df01.png](03-checklist-carga-df01.png) | Expediente `EXP-2026-000001` creado por backend, progreso `1 de 3 adjuntos` y distinción explícita entre adjunto y validado. |
| [04-vista-pdf-autenticada.png](04-vista-pdf-autenticada.png) | Visor autenticado `React-PDF` renderizando el PDF sintético (`1 / 2`) desde `GET /api/v1/documents/{id}/content` con descarga y huella SHA-256. |
| [05-versiones-documentales.png](05-versiones-documentales.png) | Historial de versiones `DOC-R01` (`v2 Vigente` y `v1 Versión anterior`) con inspección simultánea del original `v1` preservado. |
| [06-creacion-df02.png](06-creacion-df02.png) | Selección de `DF-02 — Solicitud de adquisición` con requisitos `DOC-C01` y `DOC-C02`. |
| [07-vista-imagen-autenticada.png](07-vista-imagen-autenticada.png) | Expediente `EXP-2026-000002` (`2 de 2 adjuntos`) con visor autenticado de imagen PNG (`cotizacion-proveedor.png`). |
| [08-mis-expedientes-reales.png](08-mis-expedientes-reales.png) | Listado real **Mis expedientes** mostrando ambos borradores persistidos (`EXP-2026-000002` y `EXP-2026-000001`) con filtros y paginación. |
| [09-recuperacion-borrador.png](09-recuperacion-borrador.png) | Recuperación del borrador `EXP-2026-000001` (`v6`, `3 de 3 adjuntos`) al regresar desde el listado. |
| [10-error-archivo-invalido.png](10-error-archivo-invalido.png) | Rechazo real del backend (`HTTP 415 UNSUPPORTED_MEDIA`) ante archivo `.pdf` con contenido falso, con mensaje claro y referencia de correlación. |
| [11-acceso-denegado.png](11-acceso-denegado.png) | Bloqueo por matriz de autorización (`RoleGuard`) al intentar acceder como `Administrador` a la creación de solicitudes. |
