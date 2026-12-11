# Robot UiPath Attended — DocuFlow AI (`IMP-023`)

Proyecto UiPath Studio (`27.0.207`, `.NET 10 Windows`, `isAttended=true`) que integra de manera real el backend FastAPI de DocuFlow AI (`127.0.0.1:8000`) con el Portal Legacy Administrativo independiente SIGA-Doc (`127.0.0.1:8081`) mediante automatización visual en Google Chrome y `UiPath.WebAPI.Activities`.

## Cumplimiento contractual y de seguridad (`IMP-023` · `D05` · `OBL-05`)

- **Dependencias limpias (sin paquetes innecesarios):**
  - `UiPath.System.Activities [26.10.2]`
  - `UiPath.UIAutomation.Activities [26.10.10]`
  - `UiPath.WebAPI.Activities [2.5.2]` *(resuelve `UP-08` con `NetHttpRequest` + `DeserializeJson`)*
  - Retirados `UiPath.GSuite.Activities` y `Autossential.Activities`.
- **Modo Attended explícito:** `isAttended: true`, `requiresUserInteraction: true`, `excludedLoggedData` cubre `*token*`, `*password*`, `*secret*`, `*key*`.
- **Configuración portable sin `file:///` ni secretos en Git:**
  - `apiBaseUrl` por defecto `http://127.0.0.1:8000`, `legacyPortalUrl` por defecto `http://127.0.0.1:8081`.
  - `UIPATH_API_TOKEN` se resuelve en memoria desde (1) variable de entorno `UIPATH_API_TOKEN`, (2) `.env` de la raíz del repositorio (excluido de Git) o (3) `%LOCALAPPDATA%\DocuFlowAI\uipath-runtime.env`. Nunca se imprime ni persiste en código o paquetes `.nupkg`.
- **Operaciones consumidas (contrato `v1.0.0`):**
  - `POST /api/v1/rpa/jobs/claim` (`Authorization: Bearer <UIPATH_API_TOKEN>`, `Idempotency-Key` UUID v4 nuevo por sesión).
  - `POST /api/v1/rpa/jobs/{id}/result` (`Authorization: Bearer <UIPATH_API_TOKEN>`, JSON `REGISTERED` / `FAILED` / `UNCERTAIN`).
  - La operación `POST /api/v1/rpa/jobs/{id}/retry` permanece exclusivamente bajo control del rol `ADMINISTRADOR` en DocuFlow AI.
- **Idempotencia y conciliación (`D05`):**
  - Consulta obligatoria por `expedientCode` en el portal legacy (`#search-expedient-code`, `#btn-search`) **antes** de registrar, tanto en modo `REGISTER` como en `RECONCILE`.
  - Si el registro ya existe (`#search-status = FOUND`), recupera `externalCode` y `confirmedAt` originales sin duplicar filas.
  - Verifica vigencia de `leaseUntil` y presupuesto operativo de `120 s` antes de escribir.
  - Todo fallo anterior al clic de envío se clasifica `FAILED`; todo fallo posterior al clic de envío se clasifica `UNCERTAIN` para activar modo `RECONCILE` en el reintento administrativo.

## Workflows incluidos

- **`Main.xaml`:** Proceso principal Attended (`claim` → consulta previa → registro visual `DF-01`/`DF-02` o conciliación → lectura de confirmación → callback `result`).
  - Argumentos opcionales: `in_ApiBaseUrl`, `in_LegacyPortalUrl`, `in_EnvFilePath`, `in_SimulatePreWriteFailure` (`False`), `in_SimulatePostSubmitError` (`False`), `out_Summary`.
- **`PreflightHttpCheck.xaml`:** Verificación `UP-08` usando `NetHttpRequest` contra `/health` de backend, `/health` del portal legacy y autenticación `UiPathBearer` en `/api/v1/rpa/jobs/claim`.

## Empaquetado, instalación en UiPath Assistant y ejecución

```powershell
# 1. Preparar archivo privado fuera del repo para ejecucion desde UiPath Assistant (sin copiar secretos a Git)
New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\DocuFlowAI" | Out-Null
Select-String -Path .\.env -Pattern "^UIPATH_API_TOKEN=" | ForEach-Object { $_.Line } | Set-Content "$env:LOCALAPPDATA\DocuFlowAI\uipath-runtime.env" -Encoding UTF8

# 2. Empaquetar el proyecto en el feed local de UiPath Assistant (%ProgramData%\UiPath\Packages)
& "C:\Program Files\UiPathPlatform\Robot\27.0.207-cloud.26361\UiRobot.exe" pack ".\automation\uipath\project.json" --output "$env:ProgramData\UiPath\Packages"

# 3. Ejecutar desde UiPath Assistant (GUI: proceso DocuFlow_RPA_Attended)
#    o desde linea de comandos con el Robot Attended real:
& "C:\Program Files\UiPathPlatform\Robot\27.0.207-cloud.26361\UiRobot.exe" execute --file "$env:ProgramData\UiPath\Packages\DocuFlow_RPA_Attended.1.0.0.nupkg"

# 4. Verificacion preflight HTTP UP-08:
& "C:\Program Files\UiPathPlatform\Robot\27.0.207-cloud.26361\UiRobot.exe" execute --file "$env:ProgramData\UiPath\Packages\DocuFlow_RPA_Attended.1.0.0.nupkg" --entry "PreflightHttpCheck.xaml"
```

## Selectores consumidos

Todos los selectores corresponden exactamente al contrato congelado en [legacy-portal/SELECTORS.md](../../legacy-portal/SELECTORS.md).
