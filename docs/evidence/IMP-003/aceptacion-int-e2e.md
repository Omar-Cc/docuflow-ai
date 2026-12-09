# IMP-003.4 — Informe de Aceptación de Evidencias `INT/E2E` y Preparación de `GATE-00`

| Campo | Registro |
|---|---|
| **Unidad / Etapa** | `IMP-003 — Preflight de entorno y credenciales` · **IMP-003.4 (Aceptación `INT/E2E`)** |
| **Fecha de evaluación** | 2026-12-09 (`America/Lima`) |
| **Agente evaluador** | `AGY-02 — Frontend & Integration` |
| **Fuente inspeccionada** | Carpeta externa `DocuFlow-Preflight` (conservada intacta, tratada como evidencia no confiable; cero ejecución de scripts, DLL ni workflows externos) |
| **Evidencias incorporadas** | [int-e2e/](int-e2e/) (artefactos estrictamente seleccionados y sanitizados) |
| **Resultado global `INT/E2E`** | **Aceptación parcial favorable con observaciones no bloqueantes para inicio de código** (Docker Engine/Compose + UiPath Attended + Chrome + casos válido e inválido acreditados en ejecución real; 1 `FAIL` operativo mitigable de RAM libre y 4 ítems `NOT VERIFIED` para fases posteriores) |

---

## 1. Validación `ENV2-01` a `ENV2-10` (Entorno de la segunda integrante)

| ID | Requisito | Evidencia real inspeccionada | Estado | Observaciones / Impacto |
|---|---|---|---|---|
| **ENV2-01** | Windows y PowerShell | `diagnostico-int-e2e.json`: `Microsoft Windows 11 Home Single Language`, `10.0.26200.0`, `64 bits`, PowerShell `5.1.26100.9818`. PDF págs. 1–6: sesión interactiva activa. | `PASS` | Apto para Docker Desktop (WSL 2) y UiPath Attended. |
| **ENV2-02** | RAM y almacenamiento | JSON: CPU `14 núcleos / 20 hilos`, disco `C:` `447.72 GB libres / 952.22 GB`, RAM total `15.63 GB`, **RAM libre en captura: `0.80 GB`**. | `FAIL` | CPU y disco holgados (`PASS`), pero **incumple el umbral `>= 6 GB libres`** al momento de la captura (`0.80 GB` libres). **Decisión definitiva del responsable:** riesgo operativo no bloqueante aceptado; no se autorizan cambios en `.wslconfig`, Docker Desktop ni Windows; estrategia única: cerrar manualmente programas innecesarios antes de levantar el stack y comprobar ejecución efectiva en `IMP-007`. |
| **ENV2-03** | Git y acceso al repositorio privado | JSON: `git 2.47.0` (`PASS`), `githubCli` (`MISSING`). Sin evidencia de clon ni acceso a `Omar-Cc/docuflow-ai` (ejecutado desde carpeta suelta en OneDrive). | `NOT VERIFIED` | Git instalado, pero falta invitar colaboradora (cuando se autorice) y verificar `git clone` del repo privado. No bloquea inicio de código en `DEV`. |
| **ENV2-04** | Docker Desktop, Engine y Compose | JSON: Docker Desktop `4.48.0.207573`, Client `28.5.1`, Engine `28.5.1`, Compose `2.40.2-desktop.1`. PDF pág. 1: ejecución real de `docker run --rm hello-world` (`Hello from Docker!`, imagen `amd64`) y `docker compose version`. | `PASS` | Ejecución real de contenedor Linux verificada. |
| **ENV2-05** | WSL 2 | JSON: `wsl.exe` salió con `exitCode=0`, `status=NOT_VERIFIED`, `version=null` (artefacto conocido de UTF-16LE en stdout de `wsl.exe`). `hypervisorPresent=true` y Docker Linux funcionó en Win 11 Home. | `NOT VERIFIED` | Evidencia indirecta sólida (Docker Engine Linux en Win 11 Home usa WSL 2), pero sin captura directa de `wsl --status` ni `wsl -l -v`. No bloqueante. |
| **ENV2-06** | Disponibilidad de puertos | JSON: puertos `3000`, `3001`, `5678`, `8000`, `8080`, `8081` y `9090` todos en estado `FREE`. | `PASS` | Todos los puertos previstos en Word §16 están libres. *(Nota menor: el script no registró `netsh excludedportrange`).* |
| **ENV2-07** | UiPath (`UP-01`–`UP-10`) | 9/10 `PASS` en ejecución real (`UP-01`–`UP-07`, `UP-09`, `UP-10`); 1/10 `NOT VERIFIED` (`UP-08` actividades HTTP en caché NuGet pero no instaladas/probadas en proyecto). | `PASS` *(con `UP-08` pendiente para IMP-023)* | Automatización web Chrome + Studio + Assistant + casos válido/inválido acreditados. Ver §2. |
| **ENV2-08** | Navegador de escritorio | JSON: Chrome `158.0.8127.108` y Edge `158.0.4370.61`. PDF págs. 3, 5, 6: Chrome automatizado activamente por UiPath. | `PASS` | Chrome moderno operativo con extensión UiPath. |
| **ENV2-09** | Configuración local `.env` | JSON: `dotenv.exists: false` (ejecutado fuera del repositorio clonado). | `NOT VERIFIED` | Pendiente tras clonar repo en `INT/E2E` antes de `IMP-007`/`IMP-025`/`IMP-032`. No bloquea inicio de código. |
| **ENV2-10** | Conectividad externa HTTPS/443 (D16) | JSON: `PASS` en los 6 destinos (`generativelanguage.googleapis.com`, `api.resend.com`, `github.com`, `ghcr.io`, `registry-1.docker.io`, `cloud.uipath.com`). | `PASS` | Sin bloqueos de red saliente en `INT/E2E` (sin repetir smokes Gemini ni Resend). |

---

## 2. Validación `UP-01` a `UP-10` (UiPath Attended — Estático vs. Ejecución Real)

| ID | Comprobación | Inspección estática (`project.json` / `Main.xaml` / `.objects`) | Ejecución real acreditada (PDF sanitizado págs. 2–6) | Estado |
|---|---|---|---|---|
| **UP-01** | Windows y sesión interactiva | `targetFramework=Windows`, `dotNetVersion=net10.0` | Windows 11 Home 64-bit con sesión de escritorio activa (págs. 1–6) | `PASS` |
| **UP-02** | UiPath Studio Desktop | `project.json`: `studioVersion=27.0.207.0` | Pág. 2: `Studio 2027.0.207 STS`, `Instalación en modo de usuario`; págs. 5–6: ejecución en Studio *(nota: `diagnostico-int-e2e.ps1` reportó `MISSING` por ruta user-mode distinta)* | `PASS` |
| **UP-03** | UiPath Robot y Assistant | `entryPoints` en `Main.xaml` | Pág. 2: **UiPath Assistant** abierto con indicador conectado; págs. 5–6: ejecución local del robot en sesión de usuario (`00:00:06` y `00:00:07`) | `PASS` |
| **UP-04** | Modo Attended | `project.json`: `requiresUserInteraction=true` *(nota: `isAttended=false` por plantilla estándar; ajustar en IMP-023)* | Pág. 2: instalación en modo usuario; págs. 5–6: disparo manual por operador sobre Chrome en escritorio sin infraestructura Unattended | `PASS` *(con nota IMP-023)* |
| **UP-05** | Cuenta y licencia activa | N/A | Pág. 2: **`Standard Trial License`** activa (`Proveedor de licencia: Orchestrator`, `Política de la empresa: Ninguno`). **Riesgo:** vigencia/fecha de expiración del Trial no acreditada; verificar antes de `IMP-023`/`IMP-035` | `PASS` *(riesgo vigencia Trial)* |
| **UP-06** | Extensión Chrome / Edge | `diagnostico-int-e2e.json`: `chromeExtension=METADATA_FOUND_ENABLEMENT_NOT_VERIFIED` | Pág. 3: extensión `UiPath Browser Automation 2...` visible en Chrome; págs. 5–6: interacción real en Chrome sobre `uipath-fixture-local.html` | `PASS` |
| **UP-07** | Actividades web (`UIAutomation`) | `project.json`: `UiPath.UIAutomation.Activities [26.10.10]`, `UiPath.System.Activities [26.10.2]`. `Main.xaml`: `uix:NApplicationCard`, `uix:NTypeInto`, `uix:NClick`, `uix:NGetText` con selectores reales (`id='expedient-code'`, `id='confirm'`, `id='result'`) | Págs. 3–6: ejecución real de escritura, clic y lectura de `#result` sobre Chrome | `PASS` *(limpiar paquetes extra `GSuite`/`Autossential` en IMP-023)* |
| **UP-08** | Actividades HTTP (`WebAPI`) | JSON: caché NuGet detectó `1.36.0` y `2.5.2`; **ausente en `project.json`** y sin actividad `HTTP Request` en `Main.xaml` | JSON: `liveHttpActivities=NOT_RUN`; sin ejecución HTTP real en el PDF | `NOT VERIFIED` |
| **UP-09** | Workflow local sencillo | `Main.xaml`: `Sequence`, `If`, `ui:LogMessage` (`Level="Info"`), `Throw` | Págs. 5–6: ejecuciones reales finalizadas con logs en panel *Salida* (`00:00:06` y `00:00:07`) | `PASS` |
| **UP-10** | Prueba en `uipath-fixture-local.html` (válido e inválido) | `Main.xaml` entregado corresponde al estado final (caso inválido: `Text="EXP-INVALIDO"` y `If` contra `"CODIGO NO RECONOCIDO"`; URL local sanitizada) | **Caso válido (pág. 5, TC-RPA-01):** log real de UiPath `[Información] PASS - Expediente confirmado correctamente: CONFIRMADO EXP-SINT-0001` (`00:00:06`). **Caso inválido (pág. 5 TC-RPA-02 y pág. 6):** detección real `Throw: FAIL` + log real `[Información] PASS - Codigo invalido detectado correctamente: CODIGO NO RECONOCIDO` (`00:00:07`). No fue ejecución manual del HTML. | `PASS` |

---

## 3. Inventario de incorporación selectiva y sanitización (`docs/evidence/IMP-003/int-e2e/`)

La carpeta externa original (`C:\Users\USER\Downloads\DocuFlow-Preflight\DocuFlow-Preflight`) se conservó **intacta**.

### 3.1 Artefactos incorporados y sanitizados

| Artefacto en `docs/evidence/IMP-003/int-e2e/` | Origen | Sanitización aplicada | Motivo de inclusión |
|---|---|---|---|
| [diagnostico-int-e2e.json](int-e2e/diagnostico-int-e2e.json) | `diagnostico-int-e2e.json` | Verificado 0 PII / 0 secretos (copia íntegra) | Evidencia técnica estructurada de `INT/E2E` |
| [Evidencias_INT_E2E_sanitized.pdf](int-e2e/Evidencias_INT_E2E_sanitized.pdf) | `Evidencias/Evidencias_INT_E2E.pdf` | **Redacción visual de PII** en págs. 1, 3, 5 y 6: correo institucional personal en barra de estado de Studio y ruta local `C:\Users\<usuario>\...` (verificado visualmente tras redacción; 100% de la evidencia técnica preservada) | Evidencia visual de Docker (`hello-world`, Compose), Studio 2027 STS, Assistant, extensión Chrome y logs reales TC-RPA-01/TC-RPA-02 |
| [uipath-preflight/Main.xaml](int-e2e/uipath-preflight/Main.xaml) | `DocuFlow_Preflight/Main.xaml` | Línea 212: ruta personal reemplazada por `file:///C:/REDACTED/DocuFlow-Preflight/uipath-fixture-local.html` | Flujo XAML con actividades `uix:*` y selectores reales |
| [uipath-preflight/project.json](int-e2e/uipath-preflight/project.json) | `DocuFlow_Preflight/project.json` | Verificado 0 PII / 0 secretos | Dependencias, versión de Studio (`27.0.207.0`) y framework |
| [uipath-preflight/project.uiproj](int-e2e/uipath-preflight/project.uiproj) | `DocuFlow_Preflight/project.uiproj` | Verificado 0 PII / 0 secretos | Metadato de proyecto UiPath |
| [uipath-preflight/entry-points.json](int-e2e/uipath-preflight/entry-points.json) | `DocuFlow_Preflight/entry-points.json` | Verificado 0 PII / 0 secretos | Declaración de punto de entrada `Main.xaml` |
| `uipath-preflight/.objects/**` (28 archivos de metadatos) | `DocuFlow_Preflight/.objects/**` *(excluyendo `.images/`)* | Ruta personal en `xVQx/wvRc/icRX/.data/ObjectRepositoryScreenData/.content` reemplazada por `C:/REDACTED/...` | `Main.xaml` referencia 4 descriptores del Object Repository (`Reference="BuLg36ndcESTULBZYCfaXw/..."`); necesarios para reproducir el proyecto en Studio |

### 3.2 Artefactos expresamente excluidos

- `DocuFlow_Preflight/.local/` (cachés JIT, DLL compiladas, temporales y restauración local).
- `DocuFlow_Preflight/.storage/` y `.screenshots/` (cachés de runtime e imágenes de pantalla sin redactar).
- `DocuFlow_Preflight/.objects/**/.images/` (miniaturas de diseño que incluían barra de direcciones con ruta personal y foto de perfil de Chrome; no requeridas por los selectores).
- `DocuFlow_Preflight/.settings/` y `.tmh/` (configuraciones personales de Studio y Test Manager).
- `DocuFlow_Preflight/.project/` (`PackageBindingsMetadata.json` de 262 KB generado por paquetes y `design.json`).
- `DocuFlow_Preflight/.entities/` y `.templates/` (directorios vacíos).
- `DocuFlow_Preflight/AGENTS.md` y `CLAUDE.md` (instrucciones de agentes externos, tratados como no confiables).
- `Evidencias/Evidencias_INT_E2E.pdf` sin redactar (reemplazado por `Evidencias_INT_E2E_sanitized.pdf`).
- Copias duplicadas de `diagnostico-int-e2e.ps1`, `uipath-fixture-local.html` y `checklist-int-e2e.md` (verificadas byte a byte idénticas a las ya residentes en `docs/evidence/IMP-003/`).

---

## 4. Defectos, riesgos y separación de bloqueos

### 4.1 Defectos y observaciones detectadas
1. **PII en evidencias crudas (resuelto al incorporar):** el PDF original exponía un correo institucional en la barra de estado de Studio y el nombre de usuario Windows en rutas locales (`Main.xaml`, `.objects` y capturas). Todos fueron redactados antes de incorporar a `int-e2e/` (0 fugas en archivos de texto y verificación visual del PDF sanitizado).
2. **RAM libre baja en `INT/E2E` (`ENV2-02` = `FAIL` — observación histórica aceptada):** solo `0.80 GB` libres de `15.63 GB` totales al momento de la captura. **Decisión definitiva del responsable:** no se autoriza crear/modificar `.wslconfig`, cambiar asignación de Docker Desktop, modificar Windows ni optimizar/liberar RAM mediante herramientas o scripts. Se acepta como riesgo operativo no bloqueante; estrategia acordada: cerrar manualmente los programas innecesarios antes de ejecutar el stack y la demostración, comprobando el funcionamiento efectivo en `IMP-007` sin configuraciones adicionales de memoria.
3. **Licencia `Standard Trial License` (`UP-05`):** activa hoy, pero su fecha de expiración no fue registrada. Confirmar vencimiento o disponibilidad de Community/Academic antes de `IMP-023`/`IMP-035`.
4. **Actividades HTTP no ejercitadas (`UP-08` = `NOT VERIFIED`):** presentes en caché NuGet (`1.36.0`, `2.5.2`), ausentes de `project.json`. Incorporar `UiPath.WebAPI.Activities` y validar `HTTP Request` al iniciar `IMP-023`.
5. **Calidad del proyecto UiPath prototipo:** `Main.xaml` conservó únicamente el caso inválido (el caso válido está acreditado en el log de pág. 5), usa URL `file:///` fija, `isAttended=false` y arrastra dependencias sobrantes (`UiPath.GSuite.Activities`, `Autossential.Activities`). Corregir al crear el robot definitivo en `IMP-023`.
6. **Script `diagnostico-int-e2e.ps1`:** no detectó binarios de UiPath Studio 2027 user-mode (reportó `MISSING` pese a estar instalado) ni parseó UTF-16LE de `wsl.exe --version`.

### 4.2 Diferenciación de bloqueos

| Tipo de bloqueo | Ítems | Impacto real |
|---|---|---|
| **Bloqueos que impiden comenzar código (`IMP-005` / `IMP-006`)** | **Ninguno.** | Contratos `v1.0.0` congelados (18/18 SHA-256), Gemini `PASS`, Resend `PASS` + Gmail, repo privado `Omar-Cc/docuflow-ai` operativo, Docker Engine/Compose y UiPath Attended acreditados en `INT/E2E`. |
| **Pendientes que afectan únicamente integración posterior (`PH-01` / `PH-05` / `PH-07`)** | `ENV2-03` (acceso GitHub + clon repo privado antes de `IMP-007`), `ENV2-09` (`.env` seguro en `INT/E2E` en `IMP-007`), `ENV2-05` (confirmar versión WSL en `IMP-007`), verificación efectiva del stack en `IMP-007` cerrando manualmente apps (sin modificar `.wslconfig`/memoria), `PF-24` GHCR (`IMP-007` permisos / `IMP-033` publicación), `PF-25` wheel efectivo PyMuPDF y avisos D10 (`GATE-01`), `UP-05` vigencia Trial + `UP-08` `HTTP Request` + limpieza proyecto UiPath (`IMP-023`). | Gestionables por hito obligatorio sin detener el desarrollo paralelo aislado de `IMP-005` e `IMP-006`. |

---

## 5. Recomendación fundamentada sobre cierre de `IMP-003` y `GATE-00`

- **Evaluación de `T-IMP-003`:** **Superado en el núcleo crítico P0** (Gemini `2/2`, Resend `1/1` + Gmail, Docker Engine `hello-world` + Compose en `INT/E2E`, UiPath Attended + extensión Chrome + casos válido e inválido en `INT/E2E`, provisión repo privado `DEV`). Pendientes acotados trasladados a hitos posteriores: acceso/clon de la colaboradora (`ENV2-03`), `.env` en `INT/E2E` (`ENV2-09`), versión WSL (`ENV2-05`), `HTTP Request` UiPath (`UP-08`) y GHCR (`IMP-007`/`IMP-033`). `ENV2-02` (`0.80 GB` libres al momento de la captura) se conserva como `FAIL` histórico aceptado como riesgo operativo no bloqueante (sin modificaciones a `.wslconfig` ni al sistema).
- **Evaluación de `CA-IMP-003`:** **Aceptación condicionada autorizada por el responsable (2026-12-09)** con obligaciones trasladadas por hito (`antes de IMP-007`, `IMP-007`, `GATE-01`, `IMP-023`, `IMP-033`) sin convertir `FAIL`/`NOT VERIFIED` en `PASS`.
- **Decisión registrada del responsable (2026-12-09):**
  1. **IMP-003:** aceptación condicionada registrada (estado de roadmap `en revisión`; los criterios `FAIL`/`NOT VERIFIED` permanecen explícitamente abiertos hasta sus hitos asignados).
  2. **GATE-00:** **avance condicionado autorizado hacia PH-01** para iniciar en paralelo **`IMP-005`** (`AGY-01`) e **`IMP-006`** (`AGY-02`). **No constituye un `PASS` incondicional de `GATE-00`** ni un `Definition of Done` completo mientras persistan las verificaciones trasladadas a `IMP-007`, `GATE-01`, `IMP-023` e `IMP-033`.

[Índice IMP-003](README.md) · [Checklist INT/E2E](checklist-int-e2e.md) · [Matriz PF-01 a PF-26](matriz-preflight.md)
