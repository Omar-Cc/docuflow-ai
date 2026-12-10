# Evidencias `INT/E2E` Aceptadas — `IMP-007.2` / `IMP-007.3`

| Campo | Registro |
|---|---|
| **Unidad / Etapa** | `IMP-007 — Compose y CI desde el primer incremento` · Aceptación `IMP-007.3` |
| **Fecha de ejecución `INT/E2E`** | `2026-12-09` (`19:05` – `19:16` `America/Lima`) |
| **Agente evaluador** | `AGY-01 — Backend & Architecture` |
| **Origen inspeccionado** | Carpeta externa `DocuFlow-IMP-007-INT-E2E-Evidence` (conservada intacta; tratada como evidencia no confiable; cero ejecución de scripts externos) |
| **Commit validado en `INT/E2E`** | `19b725e024c92a071206ba62869f28967bb4a15b` (rama `feat/imp-007-compose-ci`, PR #1) |
| **Resultado verificado** | **15/15 `PASS` (`INT-01` a `INT-15`) aceptados** tras contraste directo contra los 15 archivos y revisión visual de las 5 capturas PNG |

---

## 1. Control de sanitización e integridad

- **Escaneo de texto y revisión directa (10 archivos `.txt`/`.md`/`.json`):** `0` credenciales, `0` secretos (`AIza`, `re_`, tokens GitHub, claves privadas), `0` correos personales y `0` rutas personales `C:\Users\<usuario>` (clon ejecutado en `C:\Proyectos\docuflow-ai` fuera de OneDrive).
- **Inspección visual directa (5 archivos `.png`):** verificado sin barra de tareas del SO, sin foto/perfil personal de navegador, sin PII y sin rutas locales.
- **Transformaciones aplicadas al incorporar:** únicamente normalización de fin de línea `CRLF` → `LF` en los archivos de texto (`.txt`) conforme a `.gitattributes` para preservar hashes reproducibles entre Windows y Linux; los 5 `.png` se conservaron byte a byte idénticos. No se incorporó el ZIP original, `.env`, cachés, perfiles de navegador, imágenes Docker ni temporales.

---

## 2. Inventario de evidencias incorporadas (`docs/evidence/IMP-007/int-e2e/`)

| # | Archivo relativo (`int-e2e/`) | Bytes | SHA-256 | Comprobaciones cubiertas |
|---:|---|---:|---|---|
| 1 | [01-entorno.txt](int-e2e/01-entorno.txt) | 1 750 | `dbde4db684d347e41bed020b7e97d4caf49c6de2fb764b066be419a475b11025` | `INT-02`, `INT-03`, `ENV2-02`/`ENV2-05` |
| 2 | [02-repositorio.txt](int-e2e/02-repositorio.txt) | 1 705 | `31fc82a109ab7e81f9804b1b8ed1e548ff4773a33cbdc00d0e6adb161ddc734d` | `INT-01`, `ENV2-03`, `PF-23`, integridad `AGENTS.md` |
| 3 | [03-compose-config.txt](int-e2e/03-compose-config.txt) | 1 461 | `a35fa10ada101587fc71d76140102345ed03046df467daa4ae616ccf7f790b47` | `INT-04`, `INT-05`, `ENV2-09` (sintético local) |
| 4 | [04-build-y-contenedores.txt](int-e2e/04-build-y-contenedores.txt) | 32 164 | `5c6189e4f8df5f57a967cbcd601a63539909632ce69e73ca1d3c6cd1a420012e` | `INT-06`, `INT-07`, D10/PyMuPDF, UIDs no root |
| 5 | [05-http-y-cors.txt](int-e2e/05-http-y-cors.txt) | 4 821 | `ea360b64bf17b4b9142f2af7261d4cc5235ba5129468aee7dc367cb1a3044f45` | `INT-08`, `INT-09`, `INT-10`, `INT-11`, `INT-12` |
| 6 | [06-migraciones.txt](int-e2e/06-migraciones.txt) | 2 247 | `1c0d407f408297ebe3921c882ef5fcd286bb55be5d1dac7ceb9463acc091a25c` | `INT-13` (22 tablas, `0001_initial_schema`, `DELETE`) |
| 7 | [07-persistencia.txt](int-e2e/07-persistencia.txt) | 6 452 | `c5e2d97a88de00129cc502dbcfcb04e831fc05d4fb039823be702ce931e3488d` | `INT-14` (`restart` 7.4 s, volumen/inode/esquema) |
| 8 | [08-finalizacion.txt](int-e2e/08-finalizacion.txt) | 2 234 | `1b81c8d19b94d27d3235b5cec605a669f954be170da7a751c87c793ebd0c7467` | `INT-15` (`down` sin `-v`, Git limpio) |
| 9 | [informe-validacion.md](int-e2e/informe-validacion.md) | 14 584 | `e9c4b32e6b9a5a482b027f7fe0b008f6faac91ac20a4853c441b581065b34a22` | Resumen técnico integral `INT-01`–`INT-15` |
| 10 | [matriz-validacion.json](int-e2e/matriz-validacion.json) | 16 718 | `43fe584f8b0fc043de400afa89d06c3bb6b62ed1ce9d18af1dc3c3d7e9ebfad2` | Matriz estructurada `15/15 PASS` |
| 11 | [screenshots/01-home.png](int-e2e/screenshots/01-home.png) | 173 852 | `d1571bf47d2e2808d25312ce5d569019c1f0d1f2bcf5e0c9e75f28a8e295d5a8` | `INT-09`/`INT-12` (`/` en Chrome real) |
| 12 | [screenshots/02-expedients.png](int-e2e/screenshots/02-expedients.png) | 152 822 | `825e8145f5be8d10d88b4f14d349dd6516bd07fe44118a44aa7f973b8ac34530` | `INT-09`/`INT-12` (`/expedients`) |
| 13 | [screenshots/03-expedient-detail.png](int-e2e/screenshots/03-expedient-detail.png) | 80 095 | `17cf74f8639ae916e3e7828b74a6c3454f5a1dd6afa056a4b2f9a9a359a29120` | Evidencia negativa controlada (`/expedients/EXP-SINT-0002` → 404 uniforme) |
| 14 | [screenshots/04-design-system.png](int-e2e/screenshots/04-design-system.png) | 137 743 | `50dafc30d205e13584a2f82e7907beb4a8db4075286a7cb29184590c267f2403` | `INT-09`/`INT-12` (`/design-system`) |
| 15 | [screenshots/05-expedient-detail-uuid.png](int-e2e/screenshots/05-expedient-detail-uuid.png) | 145 645 | `89a36ff5a5cd3c1065d990b5ca091bf6afdded3226c75be705f14087f0851cd0` | Evidencia positiva (`/expedients/00000000-0000-4000-8000-000000000102`) |

---

## 3. Alcance de persistencia (`INT-14`) y observaciones no bloqueantes

- **Precisión sobre `INT-14`:** la evidencia `INT/E2E` (`06-migraciones.txt`, `07-persistencia.txt`) acredita la conservación del volumen persistente `docuflow-ai_docuflow_sqlite_data`, del archivo SQLite (`/data/db/docuflow.db`, mismo `inode 615101`, `417 792` bytes), del modo `journal_mode=delete`, de las `22` tablas de dominio y de la revisión Alembic `0001_initial_schema` tras `docker compose restart backend` (`7.4 s`). **No** se ejecutaron inserciones de registros de negocio en `INT/E2E`; la persistencia de registros sintéticos de auditoría RN-020 tras reinicio cuenta con evidencia separada de GitHub Actions CI (`run 48428767851`) y del smoke local `DEV`.
- **Observación 1 (no bloqueante — ruta de detalle por UUID):** `/expedients/EXP-SINT-0002` devuelve fallback SPA HTTP `200` y renderiza el 404 uniforme de aplicación (`03-expedient-detail.png`), mientras la ruta correcta del fixture es `/expedients/00000000-0000-4000-8000-000000000102` (`05-expedient-detail-uuid.png`). Se conservan ambas capturas, se corrige únicamente el ejemplo documental en [deploy/int-e2e-guide.md](../../../deploy/int-e2e-guide.md) y se registra la comprobación de navegación para `IMP-012` (sin modificar OpenAPI ni añadir resolución alternativa por código).
- **Observación 2 (no bloqueante — advertencia Nginx):** `04-build-y-contenedores.txt` registra `duplicate MIME type "text/html" in /etc/nginx/conf.d/default.conf:51`. Se documenta como mantenimiento menor no bloqueante sin modificar Nginx en esta unidad.
- **Observación 3 (no bloqueante — `ENV2-02` RAM libre):** `0.86 GB` reportados al inicio (`0.90 GB` en `01-entorno.txt`). Se conserva la observación histórica y el riesgo operativo aceptado por el responsable; el stack funcionó satisfactoriamente (`67.2 s` build + arranque) sin modificar `.wslconfig`, Docker Desktop, Windows, WSL ni servicios.
