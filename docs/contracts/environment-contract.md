# Contrato de configuración

**Contrato 1.0.0 · Ratificado en IMP-002.3.** [Word §§10, 13–16](../source/Info%20del%20proyecto.docx) · [ADR](../architecture/adr/README.md) · [D16](../architecture/adr/d16-resend-email-api.md) · [IMP-003](../roadmap/units/PH-00/IMP-003.md)

## Entornos y precedencia

La máquina actual se destina a desarrollo. La segunda integrante ejecutará el stack y las pruebas integradas. La disponibilidad declarada cubre **UiPath Studio Desktop**. Robot, Assistant cuando aplique, extensión, licencia, accesos y disponibilidad de Resend siguen pendientes de verificación en INT/E2E. GitHub Actions es CI. GHCR usa preferentemente `GITHUB_TOKEN` efímero del workflow con permisos mínimos adecuados a la operación y acceso del repositorio al paquete. Ninguna credencial GitHub/GHCR es requisito de runtime del backend. [Autenticación del registro GitHub](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)

Inyectar variables por servicio desde el entorno o almacenamiento de secretos autorizado. Evitar pasar todo el archivo de configuración a todos los contenedores. Los archivos de configuración y exclusión de secretos son responsabilidad de IMP-003.2. Los perfiles de desarrollo local pueden probar componentes en aislamiento con fixtures contractuales identificados. La ejecución integrada solo obtiene evidencia real cuando se habilitan y verifican sus componentes. El frontend recibe únicamente parámetros públicos y jamás tokens técnicos, llaves, contraseñas ni credenciales de CI.

## Nombres observados

Inventario contractual actualizado a partir de la evidencia de IMP-003.3. Los valores quedaron fuera de la formalización. La clasificación no acredita cómo están actualmente configurados los valores. “Req.” indica obligación del servicio cuando está habilitado. [Evidencia previa](../evidence/IMP-003/README.md)

| Nombre | Consumidor y propósito | Tipo y validación | Req. | Clase y valor fijado |
|---|---|---|---|---|
| APP_NAME | Backend. Identidad de servicio | Cadena no vacía | No | Pública operativa. Sin valor fijado. |
| APP_ENV | Backend. Perfil | Enum técnico local/test/ci propuesto. Distinguir integración mediante perfil documentado | Sí | Configuración. |
| APP_DEBUG | Backend. Diagnóstico | Booleano estricto. No habilitar detalles sensibles en respuestas o logs | No | Configuración. Sin valor fijado. |
| APP_TIMEZONE | Backend. Calendario local | Zona IANA. Para D06 debe ser America/Lima. Persistir instantes en UTC | Sí para reglas de fecha | Configuración. America/Lima autorizado para D06. |
| GEMINI_API_KEY | Backend IA. Autenticación proveedor | Secreto no vacío, validación real solo preflight | Sí, IA real | Secreto. |
| GEMINI_MODEL | Backend IA. Modelo inicial configurable | Identificador de Gemini no vacío. A10 fija `gemini-3.1-flash-lite` y thinking level inicial `MINIMAL`. Priorizar cuota gratuita, sin fallback. Validar esquemas DOC completos en IMP-014 | Sí, IA real | Configuración. |
| EMAIL_PROVIDER | n8n. Canal operativo | Valor exacto `resend` | Sí, correo real | Configuración fijada por D16. |
| EMAIL_FROM | n8n. Remitente | Dirección válida y permitida para el escenario y dominio de la cuenta | Sí, correo real | Configuración de cuenta sensible. |
| EMAIL_FROM_NAME | n8n. Nombre visible | Cadena acotada, sin saltos de línea ni separadores de dirección | No | Valor autorizado `DocuFlow AI`. |
| EMAIL_TEST_RECIPIENT | Smoke autorizado. Destinatario real de prueba | Una dirección expresamente autorizada. Redactar en evidencia | Sí, prueba real | Dato de contacto sensible. Fuera del envío productivo. |
| RESEND_API_KEY | n8n y smoke independiente autorizado. Permiso de envío | Secreto no vacío. Preferir alcance de envío a dominio permitido | Sí, correo real | Secreto. El backend y el frontend quedan fuera de su ámbito. |
| RESEND_API_BASE_URL | n8n y smoke autorizado. Origen | HTTPS, origen exacto `https://api.resend.com`, sin redirección a otro host con la credencial | Sí, correo real | Configuración fijada por D16. |
| JWT_SECRET_KEY | Backend identidad. Firma | Secreto rotado fuera de Git. Si se adopta HS256, capacidad de al menos 256 bits de entropía | Sí | Secreto. |
| JWT_ALGORITHM | Backend identidad. Algoritmo | Lista permitida fija de configuración y validación. HS256 es propuesta | Sí | Configuración. No confiar en el algoritmo anunciado por el token. |
| JWT_EXPIRE_MINUTES | Backend identidad. Vigencia | Entero positivo. Validar valor 15 para esta baseline | Sí | Configuración. 15 autorizado en D03. |
| UIPATH_API_TOKEN | Backend y UiPath, autenticación técnica del robot hacia DocuFlow | Secreto opaco restringido a claim y result, separado de n8n. Nombre no implica acceso al portal ni UiPath Cloud | Sí, RPA real | Secreto. |
| N8N_API_TOKEN | Backend y n8n, autenticar callback hacia DocuFlow | Secreto opaco exclusivo de callback. Confirmar mapeo con Antigravity | Sí, notificación real | Secreto. |
| N8N_ENCRYPTION_KEY | n8n. Cifrado de credenciales persistidas | Secreto estable y recuperable según política del equipo | Sí, n8n real | Secreto. |
| GF_SECURITY_ADMIN_USER | Grafana. Usuario de administración | Cadena válida sin exponer secretos | Condicional, si se configura admin | Configuración sensible de cuenta. |
| GF_SECURITY_ADMIN_PASSWORD | Grafana. Contraseña inicial | Secreto no vacío y distinto de otros servicios | Condicional | Secreto. |
| GITHUB_OWNER | CI. Propietario de repositorio/paquete | Identificador no vacío si se usa y coherente con contexto de CI | Condicional | Configuración de CI. |
| GITHUB_REPOSITORY | CI. Repositorio | Contexto owner/repo. Preferir valor provisto por Actions | Condicional | Configuración de CI. |
| GHCR_REGISTRY | CI. Registro de imágenes | Host coincidente con el registro aprobado | Condicional | Configuración de CI. |
| GHCR_USERNAME | CI. Identidad para autenticación al registro | Derivar de contexto cuando sea posible | Condicional | Configuración de CI. |
| GHCR_TOKEN | CI. Nombre existente de posible credencial alternativa | Solo si se autoriza una excepción de publicación. Preferir GITHUB_TOKEN. | No, runtime ni flujo CI preferido | Secreto. |

## Nombres contractuales para implementación

| Nombre | Servicio y finalidad | Tipo y validación | Req. | Clase |
|---|---|---|---|---|
| DATABASE_PATH, DOCUMENT_STORAGE_PATH | Backend. Base SQLite y objetos locales | Rutas absolutas dentro de volúmenes acordados. Validar persistencia y permisos | Sí en despliegue | Configuración. |
| API_PUBLIC_BASE_URL | Frontend. Base accesible al navegador | URL HTTP/HTTPS sin credenciales, origen autorizado | Sí si API no comparte origen | Pública. |
| API_ALLOWED_ORIGINS | Backend. Orígenes del navegador | Lista exacta HTTP/HTTPS. Evitar comodines con credenciales | Condicional | Configuración. |
| N8N_WEBHOOK_URL | Backend. Destino privado para despacho a n8n | URL explícita por entorno, host permitido y sin credenciales en URL | Sí, notificación real | Configuración. |
| N8N_WEBHOOK_TOKEN | Backend y n8n, autenticación de ingreso al webhook | Secreto distinto del callback y de UiPath | Sí, notificación real | Secreto. |
| GEMINI_TIMEOUT_SECONDS, IA_ATTEMPT_SECONDS, IA_LEASE_SECONDS, IA_MAX_AUTO_RETRIES | Backend IA. Límites de intento | Enteros positivos o no negativo para reintentos. Lease mayor al presupuesto del intento y presupuesto mayor o igual al timeout | Sí, IA real | Configuración. Iniciales ratificados 45, 120, 150, 2. |
| RPA_ACTION_TIMEOUT_SECONDS, RPA_ATTEMPT_SECONDS, RPA_LEASE_SECONDS, RPA_RESULT_TIMEOUT_SECONDS | UiPath y backend según parámetro. Ventanas de automatización | Enteros positivos. Presupuesto menor al lease. El servidor decide vigencia | Sí, RPA real | Configuración. Iniciales ratificados 30, 120, 180, 10. |
| N8N_HTTP_TIMEOUT_SECONDS, OUTBOX_LEASE_SECONDS, NOTIFICATION_RESULT_WAIT_SECONDS, NOTIFICATION_MAX_DISPATCHES | Backend. Despacho a n8n y espera del resultado | Enteros positivos. Lease superior a timeout HTTP. Estado incierto impide reenvío | Sí, notificación real | Configuración. Iniciales ratificados 10, 30, 120, 3. |

Los presupuestos A07 son valores iniciales aprobados y ajustables con evidencia. n8n aplica 10 s iniciales a cada solicitud de envío hacia Resend dentro del presupuesto del workflow. La configuración de despliegue se verifica en IMP-003 y en las unidades consumidoras. GITHUB_TOKEN lo proporciona GitHub Actions al workflow. Considerar permisos efectivos y entrega de imágenes bajo D10.

## Brechas a coordinar

- Los nombres `N8N_WEBHOOK_URL` y `N8N_WEBHOOK_TOKEN` cubren backend → n8n. `N8N_API_TOKEN` queda reservado al callback n8n → backend. Coordinar su configuración en las unidades responsables.
- No se observaron rutas de almacenamiento, origen público de API ni nombres de timeouts y leases. Coordinar su materialización en el entorno con la unidad responsable.
- `GHCR_TOKEN` figura en ambos archivos. El flujo preferido no lo requiere. Confirmar que el backend no recibe ninguno de los nombres GitHub/GHCR.
- IMP-003.3 acreditó el envío independiente a través de Resend. La operación del canal dentro del stack INT/E2E, su cuenta y cuota efectiva se verifican por separado. Mantener separadas las credenciales de ingreso a n8n, callback y Resend.
- Las variables SMTP quedan como antecedente histórico del plan. La matriz histórica de IMP-003 conserva el registro anterior a D16.
- Evitar que `APP_DEBUG` o los reportes de validación publiquen valores sensibles. Documentar controles de exclusión de secretos con el responsable de IMP-003.2. Este contrato deja intactos los cuatro archivos bajo su responsabilidad.

[Contratos RPA](rpa-contract.md) · [Contratos n8n/Resend](notification-contract.md)
