# Informe de Validación Real en Entorno INT/E2E — PH-01 · IMP-007.2

## 1. Fecha y entorno evaluado

| Campo | Valor observado |
|---|---|
| **Fecha y hora local** | `2026-12-09` (`19:05` – `19:16` `America/Lima`) |
| **Identidad operativa** | `INT-E2E Validator` |
| **Sistema operativo** | `Microsoft Windows 11 Home Single Language`, versión `10.0.26200` (`64 bits`) |
| **PowerShell** | `5.1.26100.9818` (`Desktop`) |
| **Git** | `git version 2.47.0.windows.1` |
| **WSL** | `WSL 2.6.1.0` · kernel `6.6.87.2-1` · WSLg `1.0.66` · Distribuciones activas: `Debian` (`Running`, v2) y `docker-desktop` (`Running`, v2) |
| **Docker Desktop / Engine / Compose** | `Docker 28.5.1` (`linux/Docker Desktop`, 20 CPUs) · `Docker Compose v2.40.2-desktop.1` |
| **Navegador verificado** | `Google Chrome 158.0.8127.108` (ejecución real vía Chrome DevTools Protocol en modo headless con perfil temporal aislado) |
| **Python preexistente en host** | `Python 3.13.14` (sin instalaciones adicionales) |
| **RAM y disco (solo lectura)** | RAM total `15.63 GB`, RAM libre al iniciar `0.86 GB` (riesgo histórico `ENV2-02` aceptado; sin modificaciones al equipo); disco `C:` `438.34 GB` libres de `952.22 GB` |
| **Restricciones de equipo** | Cumplidas al 100%: **no** se creó/modificó `.wslconfig`, **no** se modificó Docker Desktop, Windows, servicios ni firewall, y **no** se cerraron programas automáticamente. |

---

## 2. Rama y SHA verificados

| Campo | Valor |
|---|---|
| **Repositorio privado** | `https://github.com/Omar-Cc/docuflow-ai.git` |
| **Directorio local validado** | `C:\Proyectos\docuflow-ai` (clon limpio fuera de OneDrive, siguiendo `deploy/int-e2e-guide.md`) |
| **Pull Request** | `https://github.com/Omar-Cc/docuflow-ai/pull/1` (**abierto, sin merge**) |
| **Rama verificada** | `feat/imp-007-compose-ci` |
| **Commit esperado** | `19b725e024c92a071206ba62869f28967bb4a15b` |
| **Commit verificado (`HEAD` y `origin`)** | `19b725e024c92a071206ba62869f28967bb4a15b` (**coincidencia exacta**, la rama remota no avanzó) |
| **Integridad contractual (`AGENTS.md`)** | `verify_roadmap.py` (`PASS`, 58 fragmentos / 35 fichas), `verify_contracts.py` (`PASS`, `18/18` SHA-256 `v1.0.0`), `check_secrets_guard.py --tracked` (`PASS`, 320 archivos) |

---

## 3. Acciones efectivamente ejecutadas

1. **Verificación inicial del entorno (`01-entorno.txt`):** comprobación real de Windows, PowerShell, Git, WSL (`--version`, `--status`, `--list --verbose` con decodificación Unicode limpia), Docker Desktop/Engine/Compose, puertos `3000` y `8000` (libres) y lectura pasiva de RAM/disco.
2. **Clonación autorizada e integridad (`02-repositorio.txt`):** clonación real del repositorio privado en `C:\Proyectos\docuflow-ai`, checkout de `feat/imp-007-compose-ci`, verificación de `HEAD` y `git ls-remote`, y ejecución de `verify_roadmap.py`, `verify_contracts.py` y `check_secrets_guard.py --tracked`.
3. **Configuración local segura y Compose config (`03-compose-config.txt`):** creación de `.env` local desde `.env.example` (sin API keys reales), verificación de exclusión con `git check-ignore -v .env` y validación silenciosa `docker compose --env-file .env config --quiet` y `docker compose --env-file .env.example config --quiet` (`EXIT 0`).
4. **Build real y arranque del stack (`04-build-y-contenedores.txt`):** ejecución real de `docker compose --env-file .env up --build -d --wait` (`67.2 s`, `EXIT 0`), verificación de `docker compose ps`, `docker inspect`, UIDs no root (`backend=10001`, `frontend=101`), ausencia de `RESEND_API_KEY` en ambos contenedores, presencia de `PyMuPDF 2.2` y avisos D10 en la imagen `backend`, e inspección de logs sanitizados.
5. **Pruebas HTTP, CORS, SPA y PDF worker (`05-http-y-cors.txt`):** ejecución de `scripts/verify_integration_smoke.py --expect-nginx` (`EXIT 0`, 10/10 comprobaciones) complementada con validación detallada de cabeceras, cuerpo y MIME types en PowerShell.
6. **Validación real en navegador Chrome (`05-http-y-cors.txt` + `screenshots/`):** navegación real con Google Chrome `158.0.8127.108` vía CDP en `/`, `/expedients`, `/expedients/EXP-SINT-0002`, `/design-system` y ruta adicional por UUID `/expedients/00000000-0000-4000-8000-000000000102`; ejecución real de `fetch("http://127.0.0.1:8000/health")` desde `http://127.0.0.1:3000`; verificación de 0 errores de consola/excepciones/red y captura e inspección visual de 5 archivos PNG.
7. **Migraciones SQLite y persistencia tras reinicio (`06-migraciones.txt`, `07-persistencia.txt`):** consulta SQLite en modo solo lectura (`file:/data/db/docuflow.db?mode=ro`) antes del reinicio, ejecución de `docker compose restart backend`, espera a `healthy` (`7.4 s`), comprobación de `GET /health` y segunda consulta SQLite en solo lectura confirmando conservación íntegra del archivo (`inode 615101`), esquema (`22` tablas) y revisión Alembic (`0001_initial_schema`).
8. **Detención segura y empaquetado (`08-finalizacion.txt`):** ejecución de `docker compose down` sin `-v`, verificación de preservación de volúmenes e imágenes locales, comprobación final de `git status` y scripts de cierre, sanitización y generación de `DocuFlow-IMP-007-INT-E2E-Evidence.zip`.

---

## 4. Resultados de las 15 comprobaciones (`INT-01` a `INT-15`)

| ID | Comprobación | Tipo | Resultado observado | Código de salida | Evidencia | Estado |
|---|---|---|---|---:|---|---|
| **INT-01** | Clonación autorizada y SHA correcto | `real` | Clon en `C:\Proyectos\docuflow-ai`, rama `feat/imp-007-compose-ci`, SHA exacto `19b725e024c92a071206ba62869f28967bb4a15b` | `0` | `02-repositorio.txt` | **PASS** |
| **INT-02** | Git, Docker Engine y Compose operativos | `real` | Git `2.47.0`, Docker `28.5.1`, Compose `v2.40.2-desktop.1`, puertos `3000` y `8000` libres | `0` | `01-entorno.txt` | **PASS** |
| **INT-03** | WSL disponible y versión acreditada | `real` | WSL `2.6.1.0`, kernel `6.6.87.2-1`, `Debian` v2 (`Running`), `docker-desktop` v2 (`Running`) | `0` | `01-entorno.txt` | **PASS** |
| **INT-04** | `.env` local protegido | `real` | Creado desde `.env.example` sin claves externas; `.gitignore:10:*.env` lo ignora; no rastreado | `0` | `03-compose-config.txt` | **PASS** |
| **INT-05** | Docker Compose config satisfactorio | `estático` | `config --quiet` con `.env` y con `.env.example` válidos; servicios `backend`, `frontend` | `0` | `03-compose-config.txt` | **PASS** |
| **INT-06** | Build backend y frontend | `real` | Imágenes `backend:local` (`682 MB`) y `frontend:local` (`98.4 MB`) construidas y levantadas en `67.2 s` | `0` | `04-build-y-contenedores.txt` | **PASS** |
| **INT-07** | Ambos contenedores healthy | `real` | `backend` (`127.0.0.1:8000`, UID `10001`) y `frontend` (`127.0.0.1:3000`, UID `101`) `healthy`, `RestartCount=0`, `RESEND_API_KEY` ausente | `0` | `04-build-y-contenedores.txt` | **PASS** |
| **INT-08** | Health backend HTTP 200 | `real` | `GET /health` `200 {"status":"ok"}`, `X-Correlation-Id` propagado, `404 NOT_FOUND` y `405 BAD_REQUEST` sanitizados | `0` | `05-http-y-cors.txt` | **PASS** |
| **INT-09** | Frontend y rutas SPA operativos | `real` | `/nginx-health` `200 ok`; `/`, `/expedients`, `/expedients/EXP-SINT-0002`, `/design-system` `200` y renderizados en Chrome *(ver nota §6)* | `0` | `05-http-y-cors.txt`, `screenshots/*.png` | **PASS** |
| **INT-10** | CORS y comunicación HTTP real | `real` | `GET`/`OPTIONS` CORS `http://127.0.0.1:3000` permitido, origen ajeno rechazado, `fetch('/health')` real desde Chrome `200 {"status":"ok"}` | `0` | `05-http-y-cors.txt` | **PASS** |
| **INT-11** | Configuración pública y PDF worker | `real` | `/config.js` `200` (`apiPublicBaseUrl: http://127.0.0.1:8000`, sin secretos); `/assets/pdf.worker.min-CIqJB0yW.mjs` `200 application/javascript` (`1,271,915` bytes) | `0` | `05-http-y-cors.txt` | **PASS** |
| **INT-12** | Navegador sin errores inesperados | `real` | Chrome `158.0.8127.108`: `0` errores consola, `0` warnings, `0` excepciones JS, `0` fallos red, `5` capturas inspeccionadas (0 PII) | `0` | `05-http-y-cors.txt`, `screenshots/*.png` | **PASS** |
| **INT-13** | Migración inicial y 22 tablas | `real` | SQLite `mode=ro`: `/data/db/docuflow.db` (`417,792` bytes), `journal_mode=delete`, `22` tablas exactas, `alembic_version=0001_initial_schema` | `0` | `06-migraciones.txt` | **PASS** |
| **INT-14** | Persistencia tras reiniciar backend | `real` | `docker compose restart backend` -> `healthy` en `7.4 s`, `/health` `200`, mismo `inode 615101`, `22` tablas y `0001_initial_schema` intactos *(esquema/volumen; sin inserción de datos de negocio en PH-01)* | `0` | `07-persistencia.txt` | **PASS** |
| **INT-15** | Detención segura del stack | `real` | `docker compose down` (sin `-v`), contenedores detenidos, volúmenes e imágenes preservados, Git limpio | `0` | `08-finalizacion.txt` | **PASS** |

---

## 5. Evidencias generadas

Carpeta externa: `C:\Proyectos\DocuFlow-IMP-007-INT-E2E-Evidence` y archivo empaquetado `C:\Proyectos\DocuFlow-IMP-007-INT-E2E-Evidence.zip`:

- `01-entorno.txt`
- `02-repositorio.txt`
- `03-compose-config.txt`
- `04-build-y-contenedores.txt`
- `05-http-y-cors.txt`
- `06-migraciones.txt`
- `07-persistencia.txt`
- `08-finalizacion.txt`
- `screenshots/01-home.png` (`http://127.0.0.1:3000/`)
- `screenshots/02-expedients.png` (`http://127.0.0.1:3000/expedients`)
- `screenshots/03-expedient-detail.png` (`http://127.0.0.1:3000/expedients/EXP-SINT-0002` — fallback SPA + vista 404 uniforme)
- `screenshots/04-design-system.png` (`http://127.0.0.1:3000/design-system`)
- `screenshots/05-expedient-detail-uuid.png` (`http://127.0.0.1:3000/expedients/00000000-0000-4000-8000-000000000102` — detalle completo de `EXP-SINT-0002`)
- `informe-validacion.md`
- `matriz-validacion.json`

Todas las evidencias y capturas fueron revisadas para confirmar ausencia de `.env`, contraseñas, API keys, JWT, tokens de GitHub, PII, rutas personales y bases de datos completas.

---

## 6. Errores encontrados y observaciones técnicas

**No se encontraron errores bloqueantes ni fallos en ninguna de las 15 comprobaciones.** Se documentan las siguientes observaciones transparentes sin modificar código ni configuración:

1. **Ruta `/expedients/EXP-SINT-0002` en guía y prompt vs. router de `IMP-006` (observación menor de documentación):** Nginx sirve correctamente HTTP `200` (`index.html`) para `/expedients/EXP-SINT-0002` y React renderiza sin errores la vista contractual *"Expediente no disponible (HTTP 404 uniforme)"*, porque el router de detalle espera el UUID del fixture (`00000000-0000-4000-8000-000000000102`) y no el código legible (`EXP-SINT-0002`). Al navegar a `/expedients/00000000-0000-4000-8000-000000000102`, el detalle de `EXP-SINT-0002` y el panel React-PDF mock renderizaron íntegramente con `0` errores (`05-expedient-detail-uuid.png`).
2. **Advertencia menor de Nginx en arranque (`frontend-nginx.conf`):** el log del contenedor `frontend` muestra `duplicate MIME type "text/html" in /etc/nginx/conf.d/default.conf:51` (probablemente por inclusión redundante de `text/html` en `gzip_types`). No provoca errores HTTP ni de consola.
3. **Diferencia menor de comando entre instrucción y guía (`compose config`):** la instrucción solicitó `docker compose --env-file .env config --quiet` mientras `deploy/int-e2e-guide.md` indica `docker compose --env-file .env.example config --quiet`. Ambas variantes se ejecutaron con `--quiet` (sin imprimir variables) y finalizaron con `EXIT 0`.
4. **Diferenciación de persistencia (`INT-14`) y alcance `MOCK / DESARROLLO` (`INT-12`):** la persistencia acreditada en `INT/E2E` cubre volumen Docker, archivo SQLite (`inode 615101`), esquema de `22` tablas y revisión `0001_initial_schema` tras reinicio del backend; la persistencia de registros funcionales de negocio y la autenticación/trámites reales corresponden a `PH-02` en adelante (las pantallas de negocio en `PH-01` muestran explícitamente `MOCK / DESARROLLO`).

---

## 7. Bloqueos pendientes

- **Bloqueos técnicos para `IMP-007`:** **Ninguno** (`0` bloqueos; `15/15 PASS`).
- **Pendientes formales de gobernanza / fases posteriores (fuera del alcance de `IMP-007.2`):**
  - Revisión y aprobación humana para fusionar **PR #1** (`feat/imp-007-compose-ci` → `main`).
  - Revisión humana final de obligaciones **D10** (`THIRD_PARTY_NOTICES.md` y licencias `PyMuPDF 2.2`) antes de cerrar `GATE-01`.
  - Declaración formal de cierre de `GATE-01` por parte del responsable del proyecto (este informe **no** declara `GATE-01` superado).
  - Obligaciones ya trasladadas a fases posteriores en `implementation-status.md`: `UP-05`/`UP-08` UiPath (`IMP-023`), n8n/Resend integrado (`IMP-025`) y publicación GHCR (`IMP-033`).

---

## 8. Estado final de los contenedores

- **Contenedores activos:** `0` (`docker compose down` ejecutado sin `-v`, `EXIT 0`).
- **Volúmenes persistentes conservados:** `docuflow-ai_docuflow_sqlite_data` y `docuflow-ai_docuflow_documents_data`.
- **Imágenes locales conservadas:** `docuflow-ai/backend:local` (`682 MB`) y `docuflow-ai/frontend:local` (`98.4 MB`).

---

## 9. Estado final de Git

- **Repositorio `C:\Proyectos\docuflow-ai`:** rama `feat/imp-007-compose-ci`, `HEAD = 19b725e024c92a071206ba62869f28967bb4a15b`, **árbol limpio** (`0` archivos modificados, `0` commits, `0` push, `0` merge). Único archivo local adicional: `.env` correctamente ignorado por `.gitignore`.
- **Scripts de cierre (`AGENTS.md`):** `verify_roadmap.py` (`EXIT 0`), `verify_contracts.py` (`EXIT 0`), `check_secrets_guard.py --tracked` (`EXIT 0`).

---

## 10. Recomendación técnica para la aceptación de `IMP-007`

**Recomendación: FAVORABLE PARA ACEPTACIÓN TÉCNICA DE `IMP-007` (sujeta a revisión y aprobación humana del PR #1 y de D10 para `GATE-01`).**

La validación real en el equipo `INT/E2E` superó **15/15 comprobaciones (`INT-01` a `INT-15`)** con ejecución efectiva de Docker Compose, build real de `backend` y `frontend`, salud de ambos contenedores, HTTP/CORS real desde Google Chrome, rutas SPA, `/config.js`, PDF worker local, migración SQLite de `22` tablas y conservación del volumen/esquema tras reinicio controlado, todo ello sin modificar `.wslconfig`, Docker Desktop ni Windows (pese a iniciar con `0.86 GB` de RAM libre). Con esta evidencia quedan técnicamente cubiertos los pendientes `INT/E2E` previstos para `IMP-007` (`ENV2-03`, `ENV2-05`, `ENV2-09` y comprobación real del stack), quedando en manos del responsable la revisión final de D10, la fusión del PR #1 y la decisión formal sobre `GATE-01`.
