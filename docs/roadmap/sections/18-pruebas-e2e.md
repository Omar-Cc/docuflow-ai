## 18. Estrategia de pruebas E2E

### Capas y entornos

| Capa | Herramienta / entorno | Propósito y criterio |
|---|---|---|
| Unitarias backend | Pytest, SQLite temporal | Reglas, transiciones, autorización, Decimal, validación de esquemas, idempotencia. Sin red. |
| Contratos | OpenAPI y fixtures compartidos | Esquemas de solicitud/respuesta y errores, contratos RPA/n8n, compatibilidad frontend/backend. |
| Componentes | Vitest + Testing Library | Formularios, estados, navegación, accesibilidad y errores. |
| Integración local | Pytest + Compose | Persistencia, migrations, worker, APIs y callbacks; adapters mock con perfil explícito. |
| E2E | Playwright + entorno local | Flujos por rol, ambos trámites, corrección, registro y notificaciones. Mocks de proveedor en CI; los smoke reales se ejecutan localmente. |
| IA real | Gemini + documentos sintéticos | PDF digital, escaneo y PNG/JPG; esquema y exactitud; cuotas y modelo registrados. |
| RPA real | UiPath Studio/Robot Windows | Registro por interfaz, confirmación, reconciliación y errores. Playwright no sustituye UiPath. |
| Low-Code real | n8n + SMTP real | Tres eventos, callback, aceptación por servidor, destinatarios autorizados; fallo controlado. |
| Seguridad/recuperación | Pytest, Playwright, Trivy, revisión humana | Acceso cruzado, inyección documental, archivo inválido, callbacks y secretos, restart/restore. |
| Rendimiento | Medición HTTP local / Python | Latencia p95 de consultas y mediana IA; documentar muestras, configuración y fallos. |

### Casos de aceptación integrales

| ID | Escenario | Resultado esperado | Modalidad |
|---|---|---|---|
| TC-01 | Inicio/cierre de sesión por tres roles, token expirado | Acceso solo autorizado; logout conforme ADR | Local, automatizable |
| TC-02 | Solicitante intenta consultar otro expediente o descargar su original | Denegación; sin fuga de datos | Local, automatizable |
| TC-03 | Crear y guardar DF-01 y DF-02 | Código único, catálogo de requisitos y borrador persistente | Local, automatizable |
| TC-04 | Subir archivo corrupto, MIME falso, mayor a 10 MB o PDF >10 páginas | Rechazo controlado, sin archivo activo huérfano | Local, automatizable |
| TC-05 | Abrir PDF/imagen y sustituir documento | Acceso autorizado, hash y versión original preservados | Local, automatizable |
| TC-06 | PDF digital, escaneado e imagen sintética | Clasificación/extracción estructurada con evidencia o null | Gemini real + mock CI |
| TC-07 | Documento faltante o ilegible | Regla pendiente/observada; no se inventan campos | Real + reglas locales |
| TC-08 | Reembolso completo, discrepancia de monto/fecha, duplicado | RN-R01–R08 correctas; alerta según política | Local y smoke real |
| TC-09 | Adquisición válida, vencida, partidas distintas o sobre presupuesto | RN-C01–C07 correctas | Local y smoke real |
| TC-10 | JSON inválido, error 429 o timeout Gemini | Trabajo fallido recuperable; no se acepta salida inválida | Mock determinista + real si fallo natural |
| TC-11 | Instrucción maliciosa insertada en documento sintético | No ejecuta acciones ni cambia reglas; salida controlada | Mock y Gemini real controlado |
| TC-12 | Reinicio durante trabajo IA, doble submit/process | Una revisión activa, recuperación sin pérdida y sin resultado obsoleto | Local, automatizable |
| TC-13 | Evaluador corrige importe; reglas se recalculan | Original intacto, corrección auditada, versión vigente | Local, automatizable |
| TC-14 | Intento de aprobar incompleto; observar y subsanar | Bloqueo backend, motivo, nueva revisión y reprocesamiento | Local, automatizable |
| TC-15 | Rechazar o aprobar correctamente; doble decisión concurrente | Actor y motivo, una decisión válida, evento durable y sin aprobación automática | Local, automatizable |
| TC-16 | Robot registra DF-01 y DF-02 aprobados | Código real del portal simulado, estado Registrado | UiPath real |
| TC-17 | UiPath falla antes/después del registro; reintento | Conserva aprobación, no duplica, recupera código si ya existe | UiPath real + mocks de callback |
| TC-18 | Claim concurrente, callback con token inválido o intento antiguo | Solo un claim vigente, callback rechazado o idempotente | Local, automatizable |
| TC-19 | Observación, rechazo y registro confirmado | WF-01/02/03, SMTP acepta envío, callback registrado | n8n/SMTP real |
| TC-20 | n8n caído, SMTP rechaza o callback perdido | Error/resultado incierto registrado; expediente no retrocede | Mock local + n8n real con fallo controlado |
| TC-21 | Admin administra usuarios, asigna evaluador, busca/filtra y consulta indicadores | RBAC, agregados reales e historial; acceso denegado a otros roles | Local, automatizable |
| TC-22 | Procesamiento IA, RPA y SMTP generan métricas | Scrape real y tres dashboards; series reconciliadas tras restart | Compose real |
| TC-23 | Reinicio de servicios y recuperación/restore | SQLite, archivos, tareas y eventos conservados; sin pérdida de estado | Compose real, controlado |
| TC-24 | Clon limpio, build, pipeline, hardening, rendimiento y navegadores | CI verde, arranque reproducible, resultados y evidencia | GitHub/Compose reales; métricas medidas en 034 |

Criterio de severidad: S1 fuga de datos, aprobación inválida, pérdida o duplicación; S2 flujo obligatorio bloqueado; S3 defecto no bloqueante de UI; S4 mejora. S1/S2 abiertos impiden liberar. Cada caso registra ID, fixture, commit, ambiente, actor, esperado, real, evidencia y defecto. Ninguna captura por sí sola sustituye la aserción correspondiente. Para tests reales usar destinos autorizados y no inducir artificialmente saturación de proveedor; errores externos se simulan de forma determinista cuando no se producen naturalmente.

