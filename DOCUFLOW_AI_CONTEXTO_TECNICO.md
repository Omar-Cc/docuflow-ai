# DocuFlow AI — Contexto técnico del repositorio

**Corte del inventario** · 11 de diciembre de 2026, America/Lima  
**Repositorio** · `Omar-Cc/docuflow-ai`, MVP académico 1.0  
**Rama local inspeccionada** · `feat/imp-021-023-rpa-integration`, `HEAD` `328d8b2`, con cambios en el árbol de trabajo  
**Referencia local de `main`** · `1c37cad`, documentación sobre la base de código integrada `fc38c03` (PR #12)  
**Contrato vigente** · `v1.0.0`, 18 artefactos congelados, 31 operaciones OpenAPI, 22 tablas lógicas, 11 estados públicos, 35 reglas de negocio y 6 esquemas de IA

Este documento reúne el contexto para retomar el desarrollo o cargarlo en otro GPT. Describe el repositorio local y distingue el código incorporado, el trabajo en curso y los resultados respaldados por pruebas. Los enlaces relativos permiten profundizar cuando se dispone del repositorio. Las credenciales, los datos personales y los archivos de entorno locales se omiten del inventario.

## 1. Qué problema resuelve

DocuFlow AI recibe expedientes administrativos, conserva los documentos originales, extrae datos con IA y aplica reglas de negocio. Un evaluador coteja los resultados con los documentos y decide. Si aprueba, un robot atendido puede registrar el expediente en SIGA-Doc, un portal legacy simulado e independiente. n8n coordina los correos de observación, rechazo y registro confirmado. El backend es la autoridad sobre permisos, estados, importes, revisiones y decisiones.

| Trámite | Documentos del catálogo | Qué se verifica |
| --- | --- | --- |
| `DF-01` · Reembolso de gastos | `DOC-R01` Solicitud de reembolso, `DOC-R02` Comprobante de gasto, `DOC-R03` Constancia de pago | Presencia de documentos, concordancia de importes, fechas, emisor y RUC. El posible duplicado se alerta y se revisa. |
| `DF-02` · Solicitud de adquisición | `DOC-C01` Solicitud de compra, `DOC-C02` Cotización | Presencia, vigencia de la cotización en Lima, partidas, cantidades, precios, cálculos, tope presupuestal e identidad del proveedor. |

## 2. Arquitectura y stack

```text
React en el navegador ── HTTP REST / JWT ──► FastAPI ──► SQLite de DocuFlow
                                                │  └──► Volumen de originales PDF/JPEG/PNG
                                                ├────► Gemini para clasificación y extracción
                                                └────► Outbox SQLite ──► n8n ──► Resend
                                                   ◄── Callback autenticado de n8n

UiPath Attended (Windows) ◄── claim / result ──► FastAPI
         │
         └── Chrome, formulario y consulta ──► SIGA-Doc ──► SQLite propio

Prometheus ── consulta métricas de FastAPI, n8n y Prometheus
Grafana ── consulta Prometheus y muestra paneles de operación
```

| Área | Tecnología | Uso concreto |
| --- | --- | --- |
| API y dominio | Python 3.12+ (imagen principal 3.13), FastAPI, Uvicorn, Pydantic y Pydantic Settings | API REST tipada, validación de entrada y salida, configuración de entorno y monolito modular ASGI. |
| Persistencia | SQLite, SQLAlchemy, Alembic | ORM, transacciones, restricciones, consultas y migración inicial reproducible de 22 tablas. Trabajos, intentos, auditoría y outbox persisten en la misma base de DocuFlow. |
| Identidad y HTTP | PyJWT, `argon2-cffi`, HTTPX, `python-multipart` | JWT humano, hash Argon2id, cliente HTTP del backend y recepción multipart con límites. |
| Archivos e IA | PyMuPDF, Pillow, SDK `google-genai`, Gemini | Validación y lectura de PDF, validación de imágenes, extracción digital o multimodal y respuesta estructurada por clase documental. |
| Aplicación web | React 19, TypeScript 5.9, Vite 8, Node 24 y pnpm | SPA compilada y servida por Nginx sin privilegios. Vite también sirve la aplicación durante desarrollo. |
| Estado, rutas y formularios web | TanStack Query, TanStack Router, React Hook Form, Zod | Consultas, caché, polling, invalidación, navegación y validación de formularios y contratos del cliente. |
| Diseño y visualización | Tailwind CSS 4, componentes estilo shadcn/ui sobre Radix, Lucide, React-PDF/PDF.js, Recharts | Sistema de diseño, controles, iconos, visor PDF con worker local y gráficos del dashboard. |
| Integración administrativa | UiPath Studio/Assistant/Robot Attended, Chrome, XAML y `UiPath.WebAPI.Activities` | Reclamo HTTP de tareas y reporte de resultados al backend. Interacción visual con SIGA-Doc. |
| Portal legacy | Python 3.12 Alpine, `ThreadingHTTPServer`, SQLite de la biblioteca estándar, HTML/CSS generado en servidor | Formulario, búsqueda, conciliación y confirmación de registro con base y volumen separados. |
| Correo | n8n 1.88.0 y Resend Email API | Orquestación de workflows, envío por REST y retorno de resultado correlacionado. Resend es el transporte vigente según D16. |
| Observabilidad | `prometheus-client`, Prometheus 3.2.1 y Grafana 11.5.2 | Métricas HTTP, base de datos, IA, validación, RPA, notificaciones y paneles aprovisionados. |
| Calidad y entrega | Docker Compose, GitHub Actions, `uv`, Ruff, Pytest, Vitest, Testing Library, jsdom, ESLint y Prettier | Entorno local reproducible, pruebas, análisis estático, build, migraciones y smoke. GHCR es el destino previsto para imágenes de release. |

Las versiones reproducibles están en [backend/uv.lock](backend/uv.lock) y [frontend/pnpm-lock.yaml](frontend/pnpm-lock.yaml). Entre las versiones fijadas en el lockfile del backend figuran FastAPI `0.166.0`, Uvicorn `0.56.0`, SQLAlchemy `2.1.10`, Alembic `1.20.1`, Pydantic `2.14.4`, `google-genai` `3.9.0`, PyMuPDF `2.2` y Pillow `13.0.0`. El diseño D08 usa un proceso Uvicorn y ejecución interna con SQLite. Redis, Celery, RabbitMQ y WebSockets quedan fuera del stack autorizado. La UI consulta avances por HTTP.

## 3. Flujo de un expediente

1. **Identificación y alta.** El solicitante inicia sesión, elige el trámite del catálogo y crea un `BORRADOR`. El backend deriva el propietario de la sesión, genera un código visible como `EXP-AAAA-NNNNNN` y aplica la asignación D04. Usa un evaluador activo configurado para el tipo o deja el expediente pendiente de asignación. Las rutas de detalle usan el UUID interno.
2. **Custodia.** El propietario puede volver al borrador, adjuntar o sustituir archivos por requisito. La carga usa `multipart/form-data` con `docType` y `file`, `If-Match` y `Idempotency-Key`. Se verifican bytes y estructura de PDF, JPEG o PNG. El límite por archivo es de 10 000 000 bytes y el PDF admite hasta diez páginas. Otro archivo para el mismo requisito crea una nueva versión, con SHA-256 y los originales anteriores conservados. El visor recupera contenido autenticado y revoca las URL de Blob al dejar de usarlas.
3. **Presentación y revisión inmutable.** `POST /submit` congela las versiones de documentos seleccionadas y crea el trabajo IA de esa revisión en la misma transacción. Se puede presentar con faltantes, que quedan como hallazgos e impiden aprobar cuando son obligatorios. Subsanar un expediente `OBSERVADO` sigue el mismo flujo y genera otra revisión con el historial previo disponible.
4. **Procesamiento IA.** Un worker persistente reclama la tarea, reserva un intento con lease y prepara cada documento. Usa PyMuPDF para extraer texto por página si el PDF es digital. Envía bytes a Gemini si el PDF es escaneado o insuficiente en texto, o si el archivo es PNG/JPEG. El modelo por defecto es `gemini-3.1-flash-lite` con thinking `MINIMAL`. Primero clasifica y después extrae según el esquema del documento. Pydantic comprueba la salida, los campos desconocidos y las referencias de evidencia. La salida válida se publica solo para la revisión y el intento vigentes.
5. **Validación y decisión.** El motor aplica reglas deterministas a la extracción efectiva. El evaluador asignado coteja el original, los hallazgos y las referencias de página. Puede corregir campos con motivo mediante JSON Pointer (RFC 6901). La corrección se agrega al historial, incrementa la secuencia efectiva y obliga a revalidar. Aprobar requiere la validación vigente, requisitos obligatorios conformes y revisión de las alertas aplicables. Observar o rechazar exige motivo. Observar habilita subsanación. Rechazar es terminal en el MVP.
6. **Registro.** Aprobar guarda decisión, historial y tarea RPA en una transacción. `APROBADO` se registra en el historial y el estado devuelto al completar la transacción es `PENDIENTE_REGISTRO`. UiPath puede reclamar la tarea, consultar el portal, completar su formulario y reportar confirmación. FastAPI exige evidencia positiva y un intento vigente antes de pasar a `REGISTRADO`. Un fallo o incertidumbre conserva la aprobación y puede dar lugar a `ERROR_RPA` y reintento administrativo.
7. **Notificaciones.** Las decisiones de observar o rechazar y la confirmación positiva del registro generan eventos y notificaciones. El backend persiste el outbox y despacha a n8n fuera de la transacción. n8n llama a Resend y reporta el resultado a FastAPI. El correo tiene su propio ciclo de estados y no decide el estado del expediente.

Los 11 estados públicos son `BORRADOR`, `PRESENTADO`, `EN_PROCESAMIENTO_IA`, `EN_EVALUACION`, `OBSERVADO`, `APROBADO`, `RECHAZADO`, `PENDIENTE_REGISTRO`, `REGISTRO_EN_PROCESO`, `ERROR_RPA` y `REGISTRADO`. Los ciclos de IA, RPA, notificaciones y outbox guardan estados e intentos propios. [Máquina de estados](docs/domain/state-machine.md).

### IA, reglas y dinero

- Hay seis esquemas JSON Schema Draft 2020-12, uno de clasificación y cinco de extracción, con ejemplos sintéticos. La evidencia se vincula al documento, revisión, intento y, cuando procede, página y campo. El clasificador puede devolver clase desconocida o distinta del requisito. La discrepancia queda disponible para revisión y evita asociar una extracción incompatible. Las instrucciones contenidas en un documento se tratan como datos. [Esquemas de IA](docs/contracts/ai-schemas/README.md).
- Los límites por defecto de IA son 45 s por llamada externa, 120 s por intento y lease de 150 s. Los fallos transitorios admiten hasta dos reintentos automáticos por ciclo. El backend controla errores permanentes, expiraciones y resultados obsoletos. [Estados internos y parámetros](docs/domain/state-machine.md#parámetros-iniciales-de-ia).
- `rules_df01.py` y `rules_df02.py` contienen las reglas específicas. `BLOCK` representa un hallazgo que puede impedir aprobar. `WARN` requiere revisión según la regla aplicable. Por ejemplo, la duplicidad documental se alerta y el presupuesto de adquisición se compara sin tolerancia. Se utiliza PEN, `Decimal` y `ROUND_HALF_UP` para el cálculo y enteros en céntimos para los importes finales persistidos. Las tolerancias de un céntimo aplican solo donde la regla las define. Las fechas de vigencia se valoran en `America/Lima`, mientras que los instantes de auditoría se guardan en UTC. [Reglas](docs/domain/business-rules.md) · [Modelo monetario](docs/domain/data-model.md#dinero-exacto-y-cálculo-d06).

## 4. Datos, permisos y contrato HTTP

### Datos y consistencia

| Área | Tablas de SQLite DocuFlow |
| --- | --- |
| Identidad y catálogo | `users`, `procedure_types`, `procedure_requirements` |
| Expedientes y custodia | `expedients`, `documents`, `document_revisions`, `revision_documents` |
| IA y decisiones | `processing_jobs`, `processing_attempts`, `extraction_results`, `extraction_corrections`, `validation_runs`, `validation_results`, `reviews` |
| Automatización | `automation_jobs`, `automation_attempts` |
| Eventos y correo | `workflow_events`, `notifications`, `notification_attempts`, `outbox` |
| Control y trazabilidad | `audit_logs`, `idempotency_requests` |

SQLite usa `foreign_keys=ON`, `journal_mode=DELETE` y `busy_timeout=5000`. El motor usa transacciones cortas, restricciones e índices. Los cambios sensibles comprueban estado y versión con compare-and-set (CAS). Las operaciones de red se ejecutan fuera de esas transacciones. Los binarios se guardan en un volumen distinto, pasan por ubicación temporal y se promueven sin sobrescribir. La reconciliación de custodia detecta huérfanos tras un fallo. Para restaurar DocuFlow se necesitan una copia coherente de la base y sus originales. La base del portal legacy tiene su propio ciclo de respaldo. [Modelo de datos](docs/domain/data-model.md) · [Evidencia de recuperación aislada](docs/evidence/IMP-031/backend-security-recovery-and-rpa-http.md).

### Quién puede hacer qué

| Identidad | Alcance |
| --- | --- |
| `SOLICITANTE` | Crea y consulta sus expedientes. Completa, adjunta, sustituye, presenta o subsana los propios en los estados permitidos. Ve su historial y proyecciones autorizadas. |
| `EVALUADOR` | Consulta los expedientes asignados, accede a documentos y hallazgos de la revisión autorizada, puede corregir y decidir en evaluación y ve agregados de su ámbito. |
| `ADMINISTRADOR` | Gestiona usuarios, asignaciones, auditoría y reintentos autorizados. Puede evaluar un expediente asignado. El dashboard global y la vista operativa de asignación tienen alcance propio, distinto del acceso al detalle y al contenido. |
| UiPath | Principal técnico que reclama una tarea y reporta resultados de sus intentos autorizados. |
| n8n | Principal técnico de callback vinculado al intento de notificación. Usa credenciales distintas para recibir el webhook, llamar a Resend y devolver el resultado. |

El JWT humano es `HS256`, dura hasta 15 min, permanece en memoria y no tiene refresh. El backend consulta cuenta activa, rol y alcance por recurso en cada solicitud. El cierre de sesión y la expiración limpian la sesión y caché del cliente. Las contraseñas se almacenan con Argon2id. El seed inicial crea cuentas sintéticas de los tres roles con contraseña elegida en el entorno local. [Matriz de autorización](docs/domain/authorization-matrix.md).

### Inventario de las 31 operaciones

Las rutas agrupadas a continuación usan el prefijo `/api/v1`, salvo `/health` y `/metrics`.

| Área | Operaciones |
| --- | --- |
| Sesión y catálogo (3) | `POST /auth/login`, `GET /auth/me`, `GET /procedures` |
| Expedientes (4) | `GET /expedients`, `POST /expedients`, `GET /expedients/{id}`, `GET /expedients/{id}/history` |
| Documentos (3) | `POST /expedients/{id}/documents`, `GET /expedients/{id}/documents`, `GET /documents/{id}/content` |
| Presentación, IA y revisión (7) | `POST /expedients/{id}/submit`, `POST /expedients/{id}/process`, `GET /expedients/{id}/processing`, `GET /expedients/{id}/validations`, `GET /expedients/{id}/extractions`, `PATCH /extractions/{id}`, `POST /expedients/{id}/review` |
| RPA (4) | `GET /rpa/jobs`, `POST /rpa/jobs/claim`, `POST /rpa/jobs/{id}/result`, `POST /rpa/jobs/{id}/retry` |
| Notificaciones (2) | `GET /expedients/{id}/notifications`, `POST /notifications/{id}/result` |
| Administración y dashboard (6) | `GET /users`, `POST /users`, `PATCH /users/{id}`, `PATCH /expedients/{id}/assignment`, `GET /audit`, `GET /dashboard/summary` |
| Operación (2) | `GET /health`, `GET /metrics` |

`ETag` e `If-Match` controlan escrituras sobre versiones esperadas. Una versión desactualizada devuelve `412` y la ausencia de precondición requerida devuelve `428`. `Idempotency-Key` permite reintento intencional de la misma operación según el contrato. Reutilizar la clave con una solicitud distinta puede dar `409`. Las listas que lo requieren usan paginación keyset con cursor firmado. La distinción `401` (sesión o credencial), `403` (capacidad) y `404` uniforme (recurso fuera de alcance) forma parte del contrato. La ampliación E01 sigue diferida. [OpenAPI y semántica exacta](docs/contracts/openapi.yaml).

## 5. UiPath, SIGA-Doc y correo

**UiPath.** `automation/uipath/project.json` configura `DocuFlow_RPA_Attended` 1.0.0 para Windows, Studio `27.0.207.0`, `isAttended=true`, `UiPath.System.Activities` `26.10.2`, `UiPath.UIAutomation.Activities` `26.10.10` y `UiPath.WebAPI.Activities` `2.5.2`. `Main.xaml` pide `claim`, lee el snapshot mínimo aprobado y el lease, busca el `expedientCode` en Chrome antes de intentar una escritura y reporta el resultado. `REGISTER` permite registrar si corresponde. `RECONCILE` comprueba un efecto anterior incierto para evitar duplicados. El robot diferencia fallo previo al envío (`FAILED`) y posible efecto posterior (`UNCERTAIN`). Una confirmación positiva permite `REGISTERED` con código externo y evidencia. `PreflightHttpCheck.xaml` incluye verificación HTTP y prueba autenticada de claim. El equipo usa UiPath Assistant/Robot fuera de Compose. [Proyecto UiPath](automation/uipath/README.md) · [Contrato RPA](docs/contracts/rpa-contract.md).

**SIGA-Doc.** `legacy-portal/app/server.py` sirve el formulario y la búsqueda HTML (`GET /`), el registro (`POST /register`) y `GET /health`. `templates.py` contiene el HTML y CSS. `db.py` mantiene SQLite propio en `/data/legacy_portal.db` y asegura unicidad de expediente y código externo `LEG-AAAA-NNNNNN`. La búsqueda devuelve el código y el instante originales si existe un registro. La integración con UiPath usa selectores estables de consulta, registro y confirmación, por ejemplo `#search-expedient-code` y `#btn-search`. La interfaz HTML es la vía de registro expuesta al robot. [Selectores](legacy-portal/SELECTORS.md) · [Portal legacy](legacy-portal/README.md).

**n8n y Resend.** El router exportable `docuflow-notifications-router.json` recibe el webhook de backend e identifica el workflow. `WF-01` notifica observación, `WF-02` rechazo y `WF-03` registro confirmado. El outbox y el workflow mantienen identificación por evento e intento, y Resend recibe clave de idempotencia. El callback informa `ACCEPTED`, `FAILED` o `UNCERTAIN`. `ACCEPTED` requiere ID del proveedor y representa aceptación de la API. La entrega al buzón es una medición aparte. n8n conserva su estado en su volumen y tiene acceso exclusivo a `RESEND_API_KEY` en runtime. [Workflows y configuración](automation/n8n/README.md) · [Eventos](docs/contracts/integration-events.md) · [Contrato de notificaciones](docs/contracts/notification-contract.md).

## 6. Dónde editar cada cosa

| Quiero cambiar | Ruta de entrada |
| --- | --- |
| Inicio (`/`) | [`frontend/src/features/workspace/OverviewPage.tsx`](frontend/src/features/workspace/OverviewPage.tsx) |
| Login o perfil | [`frontend/src/features/identity/`](frontend/src/features/identity/) |
| Lista de expedientes, columnas, filtros y leyenda bajo la tabla | [`frontend/src/features/expedients/ExpedientsPage.tsx`](frontend/src/features/expedients/ExpedientsPage.tsx) |
| Detalle, pestañas e historial | [`ExpedientDetailPage.tsx`](frontend/src/features/expedients/ExpedientDetailPage.tsx) y [`frontend/src/features/intake/`](frontend/src/features/intake/) |
| Crear solicitud, adjuntar o sustituir | [`NewExpedientPage.tsx`](frontend/src/features/intake/NewExpedientPage.tsx), [`DocumentChecklist.tsx`](frontend/src/features/intake/DocumentChecklist.tsx) y [`DocumentUploadPanel.tsx`](frontend/src/features/intake/DocumentUploadPanel.tsx) |
| Evaluación, evidencia y decisión | [`frontend/src/features/review/`](frontend/src/features/review/) |
| Panel de negocio, automatización y administración | [`frontend/src/features/dashboard/`](frontend/src/features/dashboard/), [`frontend/src/features/automation/`](frontend/src/features/automation/) y [`frontend/src/features/admin/`](frontend/src/features/admin/) |
| Marca, menú, rutas, colores y componentes | [`AppShell.tsx`](frontend/src/layouts/AppShell.tsx), [`navigation.ts`](frontend/src/config/navigation.ts), [`router.tsx`](frontend/src/routes/router.tsx), [`styles/`](frontend/src/styles/) y [`components/`](frontend/src/components/) |
| Cliente API, tipos y esquemas frontend | [`frontend/src/api/`](frontend/src/api/), [`types/contracts.ts`](frontend/src/types/contracts.ts) y [`schemas/contracts.ts`](frontend/src/schemas/contracts.ts) |
| Lógica de backend | [`backend/app/main.py`](backend/app/main.py) registra rutas y ciclo de vida. [`backend/app/modules/`](backend/app/modules/) agrupa `identity`, `procedures`, `expedients`, `documents`, `ai`, `validation`, `reviews`, `rpa`, `notifications`, `admin` y `dashboard`. `core/`, `db/` y `audit/` contienen utilidades transversales. |
| Plantilla, formulario o CSS de SIGA-Doc | [`legacy-portal/app/templates.py`](legacy-portal/app/templates.py). Preservar los selectores usados por UiPath al editar el formulario. |
| Robot, correo, alertas y paneles técnicos | [`automation/uipath/`](automation/uipath/), [`automation/n8n/workflows/`](automation/n8n/workflows/), [`monitoring/prometheus/`](monitoring/prometheus/) y [`monitoring/grafana/`](monitoring/grafana/) |

Para localizar un texto visible, buscarlo en todo el proyecto con **Ctrl+Shift+F** en VS Code. Modificar el archivo fuente y guardar. Si el servicio está en Compose, reconstruir el componente correspondiente con los comandos de la sección siguiente y recargar el navegador.

## 7. Operación local, observabilidad y calidad

| Componente | Puerto por defecto en `127.0.0.1` | Activación, datos y salud |
| --- | --- | --- |
| DocuFlow web | `3000` | Servicio base. Nginx en `8080` interno, `/nginx-health` y `/config.js` con configuración pública. Vite en `5173` durante desarrollo. |
| FastAPI | `8000` | Servicio base. `/health`. Volúmenes `docuflow_sqlite_data` y `docuflow_documents_data`. El entrypoint corre `alembic upgrade head` y arranca un proceso Uvicorn. |
| SIGA-Doc | `8081` | Override Compose independiente, `/health`, volumen `docuflow_legacy_data`. |
| n8n | `5678` | Perfil `automation` o `full`, `/healthz`, volumen `docuflow_n8n_data`. |
| Prometheus | `9090` | Perfil `observability` o `full`, `/-/healthy`, volumen `docuflow_prometheus_data`. |
| Grafana | `3001` | Perfil `observability` o `full`, `/api/health`, volumen `docuflow_grafana_data`. |

Comandos desde la raíz del repositorio, con la configuración local ya preparada según [la guía de despliegue](deploy/README.md).

```powershell
# Solo DocuFlow web y backend
docker compose up -d --build

# DocuFlow con observabilidad, n8n y portal legacy
docker compose -f compose.yaml -f deploy/docker/compose.legacy-portal.example.yaml --profile full up -d --build

# Aplicar cambios a un solo servicio local
docker compose up -d --build --no-deps frontend
docker compose -f compose.yaml -f deploy/docker/compose.legacy-portal.example.yaml up -d --build --no-deps legacy-portal

# Integridad del repositorio y pruebas HTTP/SQLite del portal
python scripts/verify_roadmap.py
python scripts/verify_contracts.py
python scripts/check_secrets_guard.py --tracked
python -m unittest discover -s legacy-portal/tests -v
```

En `backend/`, usar `uv sync --locked`, `uv run pytest -v`, `uv run ruff check .` y `uv run ruff format --check .`. En `frontend/`, usar `pnpm install --frozen-lockfile`, `pnpm dev` para edición local, o `pnpm lint`, `pnpm typecheck`, `pnpm test` y `pnpm build` para verificar. `scripts/verify_integration_smoke.py` apoya el smoke HTTP del stack. GitHub Actions define cuatro trabajos en [ci.yml](.github/workflows/ci.yml), de integridad y secretos, backend con Alembic, frontend con build y smoke Docker Compose. La matriz `TC-01`–`TC-24` y la suite Playwright integral pertenecen a `IMP-032`. [E2E](tests/e2e/README.md).

En un entorno nuevo, preparar las variables privadas según la plantilla, levantar Compose y esperar a que el backend esté sano. Inicializar cuentas sintéticas con `docker compose exec -it backend python -m app.modules.identity.seed --prompt` y el catálogo con `docker compose exec backend python -m app.modules.procedures.seed --bind-missing-evaluator`. El seed de identidad conserva las cuentas y contraseñas existentes. Si se habilita n8n, importar los JSON con `docker compose exec n8n n8n import:workflow --separate --input=/workflows`, asociar las credenciales en n8n y activar el router conforme a la guía de automatización. UiPath se ejecuta desde el equipo Windows y usa las direcciones del host, mientras que n8n usa `http://backend:8000` dentro de la red de Compose.

La configuración se guía por `.env.example` y el contrato de entorno. Las credenciales de JWT, Gemini, UiPath, n8n y Grafana se gestionan en runtime según el componente. El frontend consume `API_PUBLIC_BASE_URL` como dato público. Las redes Compose separan el tráfico de aplicación y monitoreo. Los logs de auditoría conservan correlación con sanitización. Las métricas usan etiquetas de baja cardinalidad por ruta, estado, trámite, regla o workflow, sin identificadores personales ni contenido documental. Grafana aprovisiona `01` Infraestructura/DevOps, `02` Contenedores/servicios y `03` Aplicación/IA/automatización. El dashboard web usa datos agregados de negocio y permisos de usuario, con un propósito distinto al monitoreo técnico. [Entorno](docs/contracts/environment-contract.md) · [Métricas](monitoring/METRICS_CONTRACT.md).

## 8. Estado comprobado y trabajo pendiente

| Alcance | Qué se puede afirmar al corte |
| --- | --- |
| Base integrada | `fc38c03` y el handoff en `1c37cad` documentan la base web, backend, CI y observabilidad. La CI histórica `48710813485` registró 4/4 trabajos, 130/130 Pytest, 54/54 Vitest, Alembic sin drift y smoke Compose. Son resultados de esa base, no una reejecución completa del árbol local. |
| Código en la rama actual | El commit `328d8b2` agrega el portal SIGA-Doc y archivos del proyecto UiPath. Hay cambios locales posteriores de UiPath (`Main.xaml`, archivos de Studio), refinamientos visuales de frontend, apertura del selector desde **Adjuntar/Sustituir** y ajustes de textos en DocuFlow y SIGA-Doc. El resumen toma como referencia ese árbol local. |
| Verificación estática del inventario | Pasaron los verificadores del Word/roadmap (58 fragmentos, 35 fichas), de los 18 hashes contractuales y de secretos sobre archivos rastreados. Los XAML principal y de preflight se pudieron leer como XML. Esto acredita estructura XML, no compilación ni ejecución en UiPath. |
| Comprobación real de disponibilidad local | Los seis endpoints de salud de frontend, backend, SIGA-Doc, n8n, Prometheus y Grafana respondieron HTTP `200`. Las pruebas HTTP/SQLite del portal con datos sintéticos pasaron 3/3 en la sesión previa. La salud del stack acredita disponibilidad, no la ejecución conjunta de un expediente. |
| Evidencia funcional real documentada | La base tiene evidencia en navegador de expedientes, Gemini con PDF digital y PNG, corrección y decisión humana, aprobaciones hacia `PENDIENTE_REGISTRO`, avisos `WF-01`/`WF-02` con callback `ACCEPTED` y métricas en Prometheus y Grafana `02`/`03`. Hay evidencias separadas de contrato RPA HTTP real y recuperación/restauración aislada de SQLite y blobs. |
| Pendientes de evidencia o revisión formal | Corrida integral DocuFlow → UiPath Attended → SIGA-Doc → `REGISTERED` y reconciliación con evidencia reproducible, incluyendo `WF-03`. También quedan criterios de PDF escaneado e inyección de instrucciones con Gemini real, subsanación y administración E2E, fallo controlado n8n/Resend, reintento RPA desde la UI, panel Grafana `01`, reinicio/restore en Compose y suite Playwright integral. El README de UiPath describe la implementación. La certificación del robot se sustenta en ejecuciones y evidencias, no en la sola presencia del XAML. |
| Release y academia | Pendientes la verificación final de despliegue reproducible, Trivy/Dependabot y GHCR según los hitos, distribución bajo D10, evaluación experimental D11 y entrega académica. `GATE-00` tiene avance condicionado. `GATE-01` y `GATE-02` están cerrados formalmente. `GATE-03` a `GATE-08` esperan sus criterios y aprobación. |

Las metas D11 son reducir el tiempo de revisión al menos 50 %, alcanzar 90 % de exactitud de extracción y 90 % de éxito RPA, detectar todos los faltantes de cada caso, lograr trazabilidad completa y 95 % de aceptación de notificaciones y medir p95 de API ordinaria inferior a 1 s y mediana de documento sencillo inferior a 15 s. Son metas de evaluación sobre expedientes sintéticos. La aceptación del proveedor se mide con Resend según D16 y su contrato vigente. [Tracker](docs/roadmap/implementation-status.md) · [Evidencia de integración real](docs/evidence/real-integration/README.md) · [Handoff de demostración](docs/handoffs/DEMO-BASELINE-AND-JENNIFER-HANDOVER.md) · [D11](docs/architecture/adr/d11-evaluacion-experimental.md).

## 9. Referencias para continuar con otro GPT

1. **Leer la especificación y las decisiones.** El orden operativo es [Word original con cuatro figuras](docs/source/Info%20del%20proyecto.docx), [ADR D01–D16](docs/architecture/adr/README.md), [contrato congelado `v1.0.0`](docs/contracts/manifest-v1.0.0.json) y [roadmap preservado](docs/roadmap/master-development-roadmap.md). Si surge una contradicción, documentar fuente, impacto y opciones para decisión humana.
2. **Ubicar el cambio en la capa correcta.** Los textos y la interacción visual suelen vivir en `frontend/src/` o en la plantilla de SIGA-Doc. Los permisos, estados, idempotencia, reglas monetarias y transiciones se hacen efectivas en backend. Una ampliación contractual exige decisión y versionado formal. Los selectores del portal son una dependencia del robot.
3. **Preservar seguridad, licencia y evidencia.** Mantener `.env` fuera de Git y del contexto Docker, sin copiar credenciales entre worktrees, y usar datos sintéticos. Antes de distribuir código o imágenes con PyMuPDF, verificar el wheel efectivo y los avisos bajo D10, incluida la vía GNU AGPL v3 adoptada por el proyecto. Reportar cada prueba como estática, mock, real o no ejecutada, con alcance. [AGENTS.md](AGENTS.md) · [Estándares](docs/quality/coding-standards.md) · [Avisos de terceros](THIRD_PARTY_NOTICES.md).
4. **Consultar rama, unidad y handoff.** `main` se reserva para integración controlada. La arquitectura/backend se coordina como `AGY-01` y frontend/integración como `AGY-02`, con ramas y worktrees de alcance acotado. `docs/roadmap/units/` contiene las 35 unidades, `docs/handoffs/` las entregas técnicas y `docs/evidence/` sus comprobaciones. Antes de dar un criterio por cerrado, confirmar el registro de la unidad y la evidencia correspondiente.
