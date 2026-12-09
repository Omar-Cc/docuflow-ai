## 17. Matriz de trazabilidad

La matriz normativa individual se genera a partir del texto exacto de los RF, RNF y RN del documento original. Los campos de implementación indican unidades responsables primarias; las unidades transversales también prueban sus dependencias. Cada `T-IMP-xxx` es el conjunto de pruebas concretas declarado en la ficha de esa unidad, y `CA-IMP-xxx` su criterio de aceptación. Los TC integrales se definen en §18. Un ID de prueba es una planificación, no una evidencia de ejecución.


### 17.1. Módulos
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| MOD-01 | DocuIdentity — Autenticación y autorización | P0 | MOD-01 | PH-02, PH-06; IMP-008, IMP-009, IMP-027 | TC-01, TC-02, TC-21; T-IMP-008, T-IMP-009, T-IMP-027 | CA-IMP-008, CA-IMP-009, CA-IMP-027 |
| MOD-02 | DocuProcedures — Tipos de trámites y requisitos | P0 | MOD-02 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| MOD-03 | DocuInbox — Recepción de solicitudes y expedientes | P0 | MOD-03 | PH-02, PH-03, PH-04; IMP-010, IMP-012, IMP-013, IMP-019, IMP-020 | TC-02, TC-03, TC-05, TC-07, TC-10, TC-12, TC-13, TC-14, TC-15; T-IMP-010, T-IMP-012, T-IMP-013, T-IMP-019, T-IMP-020 | CA-IMP-010, CA-IMP-012, CA-IMP-013, CA-IMP-019, CA-IMP-020 |
| MOD-04 | DocuVault — Almacenamiento y visualización documental | P0 | MOD-04 | PH-02, PH-03; IMP-011, IMP-012, IMP-018 | TC-02, TC-03, TC-04, TC-05, TC-06, TC-07, TC-10; T-IMP-011, T-IMP-012, T-IMP-018 | CA-IMP-011, CA-IMP-012, CA-IMP-018 |
| MOD-05 | DocuExtract AI — Extracción y clasificación inteligente | P0 | MOD-05 | PH-03; IMP-013, IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-013, T-IMP-014, T-IMP-017 | CA-IMP-013, CA-IMP-014, CA-IMP-017 |
| MOD-06 | DocuValidator — Validación de requisitos y consistencia | P0 | MOD-06 | PH-03; IMP-015, IMP-016, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-015, T-IMP-016, T-IMP-017 | CA-IMP-015, CA-IMP-016, CA-IMP-017 |
| MOD-07 | DocuReview — Evaluación y decisión humana | P0 | MOD-07 | PH-03, PH-04; IMP-018, IMP-019, IMP-020 | TC-06, TC-07, TC-10, TC-13, TC-14, TC-15; T-IMP-018, T-IMP-019, T-IMP-020 | CA-IMP-018, CA-IMP-019, CA-IMP-020 |
| MOD-08 | DocuAutopilot — Registro automatizado mediante UiPath | P0 | MOD-08 | PH-05; IMP-021, IMP-022, IMP-023, IMP-026 | TC-16, TC-17, TC-18, TC-19, TC-20; T-IMP-021, T-IMP-022, T-IMP-023, T-IMP-026 | CA-IMP-021, CA-IMP-022, CA-IMP-023, CA-IMP-026 |
| MOD-09 | DocuNotify — Notificaciones mediante n8n y SMTP | P0 | MOD-09 | PH-05; IMP-024, IMP-025, IMP-026 | TC-16, TC-17, TC-19, TC-20; T-IMP-024, T-IMP-025, T-IMP-026 | CA-IMP-024, CA-IMP-025, CA-IMP-026 |
| MOD-10 | DocuTrace — Auditoría y seguimiento | P0 | MOD-10 | PH-01, PH-04, PH-05; IMP-005, IMP-019, IMP-022, IMP-024, IMP-026 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024, T-IMP-026 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024, CA-IMP-026 |
| MOD-11 | DocuInsights — Dashboard e indicadores administrativos | P1 | MOD-11 | PH-06; IMP-028 | TC-21; T-IMP-028 | CA-IMP-028 |
| MOD-12 | DocuMonitor — Observabilidad con Grafana | P1 | MOD-12 | PH-06; IMP-029, IMP-030 | TC-22; T-IMP-029, T-IMP-030 | CA-IMP-029, CA-IMP-030 |
| MOD-13 | DocuReports — Exportaciones PDF y Excel | P2 | MOD-13 | Diferido | — | No condiciona MVP |
| MOD-14 | DocuAgent — Asistente conversacional con herramientas | P2 | MOD-14 | Diferido | — | No condiciona MVP |

### 17.2. Requisitos funcionales (35)
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| RF-001 | El sistema deberá permitir iniciar y cerrar sesión. | P0 | MOD-01 | PH-02; IMP-008, IMP-009 | TC-01, TC-02, TC-21; T-IMP-008, T-IMP-009 | CA-IMP-008, CA-IMP-009 |
| RF-002 | El sistema deberá controlar el acceso según el rol y la propiedad del expediente. | P0 | MOD-01 | PH-02, PH-06; IMP-008, IMP-027 | TC-01, TC-02, TC-21; T-IMP-008, T-IMP-027 | CA-IMP-008, CA-IMP-027 |
| RF-003 | El sistema deberá permitir seleccionar uno de los dos tipos de trámites. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| RF-004 | El sistema deberá permitir crear expedientes con código único. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| RF-005 | El sistema deberá permitir guardar solicitudes como borrador. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-010, IMP-012 | TC-02, TC-03, TC-05; T-IMP-010, T-IMP-012 | CA-IMP-010, CA-IMP-012 |
| RF-006 | El sistema deberá permitir adjuntar documentos obligatorios. | P0 | MOD-02, MOD-03, MOD-04 | PH-02; IMP-011, IMP-012 | TC-02, TC-03, TC-04, TC-05; T-IMP-011, T-IMP-012 | CA-IMP-011, CA-IMP-012 |
| RF-007 | El sistema deberá verificar los formatos y tamaños de los archivos. | P0 | MOD-04 | PH-02; IMP-011 | TC-02, TC-04, TC-05; T-IMP-011 | CA-IMP-011 |
| RF-008 | El sistema deberá permitir visualizar los documentos originales. | P0 | MOD-02, MOD-03, MOD-04, MOD-07 | PH-02, PH-03; IMP-011, IMP-012, IMP-018 | TC-02, TC-03, TC-04, TC-05, TC-06, TC-07, TC-10; T-IMP-011, T-IMP-012, T-IMP-018 | CA-IMP-011, CA-IMP-012, CA-IMP-018 |
| RF-009 | El sistema deberá identificar el tipo de documento mediante IA. | P0 | MOD-05 | PH-03; IMP-014 | TC-06, TC-07, TC-10, TC-11; T-IMP-014 | CA-IMP-014 |
| RF-010 | El sistema deberá extraer información estructurada mediante Gemini. | P0 | MOD-05 | PH-03; IMP-014 | TC-06, TC-07, TC-10, TC-11; T-IMP-014 | CA-IMP-014 |
| RF-011 | El sistema deberá procesar imágenes y documentos escaneados. | P0 | MOD-05 | PH-03; IMP-014 | TC-06, TC-07, TC-10, TC-11; T-IMP-014 | CA-IMP-014 |
| RF-012 | El sistema deberá verificar los requisitos obligatorios. | P0 | MOD-05, MOD-06 | PH-03; IMP-015, IMP-016, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-015, T-IMP-016, T-IMP-017 | CA-IMP-015, CA-IMP-016, CA-IMP-017 |
| RF-013 | El sistema deberá detectar inconsistencias entre documentos. | P0 | MOD-05, MOD-06 | PH-03; IMP-015, IMP-016, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-015, T-IMP-016, T-IMP-017 | CA-IMP-015, CA-IMP-016, CA-IMP-017 |
| RF-014 | El sistema deberá detectar posibles documentos duplicados. | P0 | MOD-06 | PH-03; IMP-015, IMP-016 | TC-07, TC-08, TC-09; T-IMP-015, T-IMP-016 | CA-IMP-015, CA-IMP-016 |
| RF-015 | El sistema deberá generar observaciones comprensibles. | P0 | MOD-04, MOD-05, MOD-06, MOD-07 | PH-03; IMP-017, IMP-018 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-12; T-IMP-017, T-IMP-018 | CA-IMP-017, CA-IMP-018 |
| RF-016 | El sistema deberá mostrar los resultados de extracción al evaluador. | P0 | MOD-04, MOD-07 | PH-03; IMP-018 | TC-06, TC-07, TC-10; T-IMP-018 | CA-IMP-018 |
| RF-017 | El evaluador deberá poder corregir información extraída. | P0 | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RF-018 | El evaluador deberá poder aprobar, observar o rechazar un expediente. | P0 | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RF-019 | El solicitante deberá poder subsanar un expediente observado. | P0 | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RF-020 | El sistema deberá generar tareas RPA para expedientes aprobados. | P0 | MOD-08, MOD-10 | PH-05; IMP-022 | TC-16, TC-17, TC-18; T-IMP-022 | CA-IMP-022 |
| RF-021 | UiPath deberá registrar los expedientes mediante la interfaz del portal legacy. | P0 | MOD-08 | PH-05; IMP-021, IMP-023 | TC-16, TC-17; T-IMP-021, T-IMP-023 | CA-IMP-021, CA-IMP-023 |
| RF-022 | El sistema deberá almacenar el código de registro externo. | P0 | MOD-08, MOD-09, MOD-10 | PH-05; IMP-022, IMP-023, IMP-026 | TC-16, TC-17, TC-18, TC-19, TC-20; T-IMP-022, T-IMP-023, T-IMP-026 | CA-IMP-022, CA-IMP-023, CA-IMP-026 |
| RF-023 | El sistema deberá permitir reintentar registros RPA fallidos. | P0 | MOD-08, MOD-09, MOD-10 | PH-05; IMP-022, IMP-023, IMP-026 | TC-16, TC-17, TC-18, TC-19, TC-20; T-IMP-022, T-IMP-023, T-IMP-026 | CA-IMP-022, CA-IMP-023, CA-IMP-026 |
| RF-024 | n8n deberá ejecutar workflows asociados a eventos administrativos. | P0 | MOD-09, MOD-10 | PH-05; IMP-024, IMP-025 | TC-19, TC-20; T-IMP-024, T-IMP-025 | CA-IMP-024, CA-IMP-025 |
| RF-025 | El sistema deberá enviar notificaciones mediante SMTP real. | P0 | MOD-09 | PH-05; IMP-025 | TC-19, TC-20; T-IMP-025 | CA-IMP-025 |
| RF-026 | El sistema deberá registrar el resultado de las notificaciones. | P0 | MOD-08, MOD-09, MOD-10 | PH-05; IMP-024, IMP-025, IMP-026 | TC-16, TC-17, TC-19, TC-20; T-IMP-024, T-IMP-025, T-IMP-026 | CA-IMP-024, CA-IMP-025, CA-IMP-026 |
| RF-027 | El sistema deberá permitir consultar el estado de los expedientes. | P0 | MOD-02, MOD-03, MOD-04, MOD-07, MOD-08, MOD-09, MOD-10 | PH-02, PH-03, PH-04, PH-05; IMP-010, IMP-012, IMP-018, IMP-020, IMP-026 | TC-02, TC-03, TC-05, TC-06, TC-07, TC-10, TC-13, TC-14, TC-15, TC-16, TC-17, TC-19, TC-20; T-IMP-010, T-IMP-012, T-IMP-018, T-IMP-020, T-IMP-026 | CA-IMP-010, CA-IMP-012, CA-IMP-018, CA-IMP-020, CA-IMP-026 |
| RF-028 | El sistema deberá mantener un historial de operaciones y decisiones. | P0 | MOD-03, MOD-07, MOD-08, MOD-09, MOD-10 | PH-01, PH-04, PH-05; IMP-005, IMP-019, IMP-022, IMP-024 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024 |
| RF-029 | El sistema deberá visualizar indicadores administrativos. | P1 | MOD-11 | PH-06; IMP-028 | TC-21; T-IMP-028 | CA-IMP-028 |
| RF-030 | El sistema deberá permitir filtrar y buscar expedientes. | P1 | MOD-01, MOD-11 | PH-06; IMP-027, IMP-028 | TC-21; T-IMP-027, T-IMP-028 | CA-IMP-027, CA-IMP-028 |
| RF-031 | El sistema deberá exponer métricas operativas para Prometheus. | P1 | MOD-12 | PH-06; IMP-029 | TC-22; T-IMP-029 | CA-IMP-029 |
| RF-032 | Grafana deberá visualizar las métricas recopiladas. | P1 | MOD-12 | PH-06; IMP-030 | TC-22; T-IMP-030 | CA-IMP-030 |
| RF-033 | El administrador deberá poder gestionar usuarios y asignaciones. | P1 | MOD-01 | PH-06; IMP-027 | TC-21; T-IMP-027 | CA-IMP-027 |
| RF-034 | El sistema deberá permitir exportar reportes en PDF. | P2 | MOD-13 | Diferido | — | No condiciona MVP |
| RF-035 | El sistema deberá permitir exportar indicadores en Excel. | P2 | MOD-13 | Diferido | — | No condiciona MVP |

### 17.3. Requisitos no funcionales (18)
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| RNF-001 | Las consultas ordinarias de la API deberán responder en menos de 1 segundo en el entorno de prueba, como objetivo p95. | Obligatorio | Transversal | PH-08; IMP-034 | TC-22, TC-24; T-IMP-034 | CA-IMP-034 |
| RNF-002 | El procesamiento de un documento sencillo deberá tener como objetivo una mediana inferior a 15 segundos. | Obligatorio | MOD-05 | PH-03, PH-08; IMP-014, IMP-034 | TC-06, TC-07, TC-10, TC-11, TC-22, TC-24; T-IMP-014, T-IMP-034 | CA-IMP-014, CA-IMP-034 |
| RNF-003 | La interfaz deberá mostrar progreso, errores, observaciones y resultados sin recargar innecesariamente la página. | Obligatorio | MOD-02, MOD-03, MOD-04, MOD-07, MOD-08, MOD-09, MOD-10, MOD-11 | PH-01, PH-02, PH-03, PH-04, PH-05, PH-06; IMP-006, IMP-012, IMP-018, IMP-020, IMP-026, IMP-028 | TC-01, TC-03, TC-05, TC-06, TC-07, TC-10, TC-13, TC-14, TC-15, TC-16, TC-17, TC-19, TC-20, TC-21, TC-24; T-IMP-006, T-IMP-012, T-IMP-018, T-IMP-020, T-IMP-026, T-IMP-028 | CA-IMP-006, CA-IMP-012, CA-IMP-018, CA-IMP-020, CA-IMP-026, CA-IMP-028 |
| RNF-004 | El acceso deberá utilizar JWT con expiración y autorización por roles. | Obligatorio | MOD-01 | PH-02, PH-06, PH-07; IMP-008, IMP-027, IMP-031 | TC-01, TC-02, TC-04, TC-11, TC-18, TC-20, TC-21, TC-23, TC-24; T-IMP-008, T-IMP-027, T-IMP-031 | CA-IMP-008, CA-IMP-027, CA-IMP-031 |
| RNF-005 | Las contraseñas deberán almacenarse mediante Argon2id. | Obligatorio | MOD-01 | PH-02; IMP-008 | TC-01, TC-02, TC-21; T-IMP-008 | CA-IMP-008 |
| RNF-006 | Los documentos no deberán ser accesibles mediante URLs públicas sin autorización. | Obligatorio | MOD-01, MOD-04 | PH-02, PH-07; IMP-008, IMP-011, IMP-031 | TC-01, TC-02, TC-04, TC-05, TC-11, TC-18, TC-20, TC-21, TC-23, TC-24; T-IMP-008, T-IMP-011, T-IMP-031 | CA-IMP-008, CA-IMP-011, CA-IMP-031 |
| RNF-007 | Se utilizarán documentos ficticios o anonimizados para las pruebas de IA. | Obligatorio | MOD-05 | PH-00, PH-03, PH-07, PH-08; IMP-003, IMP-014, IMP-031, IMP-034 | TC-02, TC-04, TC-06, TC-07, TC-10, TC-11, TC-16, TC-18, TC-19, TC-20, TC-22, TC-23, TC-24; T-IMP-003, T-IMP-014, T-IMP-031, T-IMP-034 | CA-IMP-003, CA-IMP-014, CA-IMP-031, CA-IMP-034 |
| RNF-008 | El backend deberá organizarse en módulos con responsabilidades delimitadas. | Obligatorio | MOD-10 | PH-01; IMP-004, IMP-005 | TC-23, TC-24; T-IMP-004, T-IMP-005 | CA-IMP-004, CA-IMP-005 |
| RNF-009 | Los servicios principales deberán ejecutarse mediante Docker Compose. | Obligatorio | Transversal | PH-01, PH-07; IMP-007, IMP-033 | TC-23, TC-24; T-IMP-007, T-IMP-033 | CA-IMP-007, CA-IMP-033 |
| RNF-010 | Los datos y documentos deberán mantenerse después de reiniciar los contenedores. | Obligatorio | MOD-04, MOD-08, MOD-10 | PH-01, PH-02, PH-05, PH-07; IMP-005, IMP-011, IMP-021, IMP-031, IMP-033 | TC-02, TC-04, TC-05, TC-11, TC-16, TC-17, TC-18, TC-20, TC-23, TC-24; T-IMP-005, T-IMP-011, T-IMP-021, T-IMP-031, T-IMP-033 | CA-IMP-005, CA-IMP-011, CA-IMP-021, CA-IMP-031, CA-IMP-033 |
| RNF-011 | Los errores de Gemini, RPA y SMTP deberán gestionarse sin pérdida del expediente. | Obligatorio | MOD-03, MOD-05, MOD-08, MOD-09, MOD-10 | PH-03, PH-05, PH-07; IMP-013, IMP-014, IMP-022, IMP-024, IMP-031 | TC-02, TC-04, TC-06, TC-07, TC-10, TC-11, TC-12, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23, TC-24; T-IMP-013, T-IMP-014, T-IMP-022, T-IMP-024, T-IMP-031 | CA-IMP-013, CA-IMP-014, CA-IMP-022, CA-IMP-024, CA-IMP-031 |
| RNF-012 | El backend deberá exponer métricas de procesamiento, latencia y errores. | Obligatorio | MOD-12 | PH-06; IMP-029, IMP-030 | TC-22; T-IMP-029, T-IMP-030 | CA-IMP-029, CA-IMP-030 |
| RNF-013 | Las transiciones críticas deberán identificar fecha, actor y resultado. | Obligatorio | MOD-03, MOD-07, MOD-08, MOD-09, MOD-10 | PH-01, PH-04, PH-05, PH-08; IMP-005, IMP-019, IMP-022, IMP-024, IMP-034 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-22, TC-23, TC-24; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024, T-IMP-034 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024, CA-IMP-034 |
| RNF-014 | Las pruebas automatizadas deberán ejecutarse mediante GitHub Actions. | Obligatorio | Transversal | PH-01, PH-07; IMP-007, IMP-033 | TC-23, TC-24; T-IMP-007, T-IMP-033 | CA-IMP-007, CA-IMP-033 |
| RNF-015 | La aplicación deberá funcionar en navegadores modernos de escritorio. | Obligatorio | Transversal | PH-01, PH-07; IMP-006, IMP-032 | TC-01, TC-03, TC-24; T-IMP-006, T-IMP-032 | CA-IMP-006, CA-IMP-032 |
| RNF-016 | El MVP deberá admitir archivos individuales de hasta 10 MB y PDF de hasta 10 páginas. | Obligatorio | MOD-04 | PH-02; IMP-011 | TC-02, TC-04, TC-05; T-IMP-011 | CA-IMP-011 |
| RNF-017 | Las credenciales, modelos de IA y parámetros de integración deberán gestionarse mediante variables de entorno. | Obligatorio | MOD-09, MOD-10 | PH-00, PH-01, PH-05, PH-07; IMP-003, IMP-004, IMP-005, IMP-025, IMP-033 | TC-06, TC-16, TC-19, TC-20, TC-23, TC-24; T-IMP-003, T-IMP-004, T-IMP-005, T-IMP-025, T-IMP-033 | CA-IMP-003, CA-IMP-004, CA-IMP-005, CA-IMP-025, CA-IMP-033 |
| RNF-018 | Las tareas fallidas deberán conservar su estado y permitir recuperación o reintento controlado. | Obligatorio | MOD-03, MOD-05, MOD-08, MOD-09, MOD-10 | PH-03, PH-05, PH-07; IMP-013, IMP-022, IMP-024, IMP-031 | TC-02, TC-04, TC-07, TC-10, TC-11, TC-12, TC-16, TC-17, TC-18, TC-19, TC-20, TC-23, TC-24; T-IMP-013, T-IMP-022, T-IMP-024, T-IMP-031 | CA-IMP-013, CA-IMP-022, CA-IMP-024, CA-IMP-031 |

### 17.4. Reglas de negocio (35)
| ID | Descripción de la fuente | Prioridad | Módulos | Fase / implementación | Pruebas | Aceptación |
|---|---|---|---|---|---|---|
| RN-001 | Cada expediente tendrá un identificador único generado por el sistema. | Obligatorio | MOD-02, MOD-03 | PH-02; IMP-010 | TC-02, TC-03; T-IMP-010 | CA-IMP-010 |
| RN-002 | Cada expediente pertenecerá a un único tipo de trámite. | Obligatorio | MOD-02, MOD-03 | PH-02; IMP-010 | TC-02, TC-03; T-IMP-010 | CA-IMP-010 |
| RN-003 | El solicitante únicamente podrá consultar sus propios expedientes. | Obligatorio | MOD-01, MOD-02, MOD-03, MOD-04 | PH-02, PH-06; IMP-008, IMP-010, IMP-011, IMP-027 | TC-01, TC-02, TC-03, TC-04, TC-05, TC-21; T-IMP-008, T-IMP-010, T-IMP-011, T-IMP-027 | CA-IMP-008, CA-IMP-010, CA-IMP-011, CA-IMP-027 |
| RN-004 | Solo se admitirán documentos PDF, JPG y PNG que superen las validaciones de archivo. | Obligatorio | MOD-04 | PH-02; IMP-011 | TC-02, TC-04, TC-05; T-IMP-011 | CA-IMP-011 |
| RN-005 | Un expediente podrá presentarse con requisitos faltantes para que estos sean identificados durante la validación. | Obligatorio | MOD-03, MOD-05 | PH-03; IMP-013 | TC-07, TC-10, TC-12; T-IMP-013 | CA-IMP-013 |
| RN-006 | Los documentos originales no podrán sobrescribirse durante una subsanación; se conservará su historial. | Obligatorio | MOD-03, MOD-04, MOD-07, MOD-10 | PH-02, PH-04; IMP-011, IMP-019 | TC-02, TC-04, TC-05, TC-13, TC-14, TC-15; T-IMP-011, T-IMP-019 | CA-IMP-011, CA-IMP-019 |
| RN-007 | La información extraída por IA deberá cumplir el esquema definido mediante Pydantic. | Obligatorio | MOD-05, MOD-06 | PH-03; IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-014, T-IMP-017 | CA-IMP-014, CA-IMP-017 |
| RN-008 | La IA no deberá inventar información que no aparezca en los documentos. | Obligatorio | MOD-05, MOD-06 | PH-03; IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-014, T-IMP-017 | CA-IMP-014, CA-IMP-017 |
| RN-009 | Los campos ausentes o ilegibles se marcarán como pendientes de verificación. | Obligatorio | MOD-05, MOD-06 | PH-03; IMP-014, IMP-017 | TC-06, TC-07, TC-08, TC-09, TC-10, TC-11, TC-12; T-IMP-014, T-IMP-017 | CA-IMP-014, CA-IMP-017 |
| RN-010 | El evaluador podrá corregir los campos extraídos, dejando evidencia de los cambios. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-011 | Un expediente no podrá aprobarse mientras tenga requisitos obligatorios incumplidos. | Obligatorio | MOD-03, MOD-06, MOD-07, MOD-10 | PH-03, PH-04; IMP-015, IMP-016, IMP-019 | TC-07, TC-08, TC-09, TC-13, TC-14, TC-15; T-IMP-015, T-IMP-016, T-IMP-019 | CA-IMP-015, CA-IMP-016, CA-IMP-019 |
| RN-012 | La aprobación, observación y rechazo serán decisiones humanas. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-013 | Toda observación o rechazo deberá incluir una justificación. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-014 | Los expedientes observados podrán subsanarse y volver a presentarse. | Obligatorio | MOD-03, MOD-07, MOD-10 | PH-04; IMP-019, IMP-020 | TC-13, TC-14, TC-15; T-IMP-019, T-IMP-020 | CA-IMP-019, CA-IMP-020 |
| RN-015 | Solo los expedientes aprobados podrán generar una tarea de registro RPA. | Obligatorio | MOD-03, MOD-07, MOD-08, MOD-10 | PH-04, PH-05; IMP-019, IMP-022 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18; T-IMP-019, T-IMP-022 | CA-IMP-019, CA-IMP-022 |
| RN-016 | El portal legacy impedirá registros duplicados mediante el código único del expediente. | Obligatorio | MOD-08 | PH-05; IMP-021, IMP-023 | TC-16, TC-17; T-IMP-021, T-IMP-023 | CA-IMP-021, CA-IMP-023 |
| RN-017 | Un fallo de RPA no invalidará la aprobación administrativa. | Obligatorio | MOD-08, MOD-10 | PH-05; IMP-022, IMP-023 | TC-16, TC-17, TC-18; T-IMP-022, T-IMP-023 | CA-IMP-022, CA-IMP-023 |
| RN-018 | El expediente se considerará registrado únicamente después de recibir la confirmación del portal legacy. | Obligatorio | MOD-08, MOD-10 | PH-05; IMP-022, IMP-023 | TC-16, TC-17, TC-18; T-IMP-022, T-IMP-023 | CA-IMP-022, CA-IMP-023 |
| RN-019 | Los fallos de correo serán independientes del estado administrativo. | Obligatorio | MOD-08, MOD-09, MOD-10 | PH-05; IMP-024, IMP-025, IMP-026 | TC-16, TC-17, TC-19, TC-20; T-IMP-024, T-IMP-025, T-IMP-026 | CA-IMP-024, CA-IMP-025, CA-IMP-026 |
| RN-020 | Las decisiones y operaciones críticas deberán registrarse en la auditoría. | Obligatorio | MOD-01, MOD-03, MOD-07, MOD-08, MOD-09, MOD-10 | PH-01, PH-04, PH-05, PH-06; IMP-005, IMP-019, IMP-022, IMP-024, IMP-027 | TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20, TC-21, TC-23; T-IMP-005, T-IMP-019, T-IMP-022, T-IMP-024, T-IMP-027 | CA-IMP-005, CA-IMP-019, CA-IMP-022, CA-IMP-024, CA-IMP-027 |
| RN-R01 | El expediente deberá contener los tres documentos obligatorios definidos. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R02 | El monto solicitado deberá coincidir con el importe sustentado. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R03 | El importe de la evidencia de pago deberá ser consistente con el comprobante. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R04 | Las fechas documentales no podrán ser posteriores a la fecha de presentación. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R05 | Los importes deberán ser mayores que cero. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R06 | Un comprobante previamente utilizado en otro expediente deberá generar una alerta de duplicidad. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R07 | Los datos del emisor deberán estar presentes y ser legibles. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-R08 | El RUC deberá cumplir el formato de 11 dígitos, sin afirmar que ha sido verificado ante SUNAT. | Obligatorio | MOD-06 | PH-03; IMP-015 | TC-07, TC-08; T-IMP-015 | CA-IMP-015 |
| RN-C01 | El expediente deberá contener la solicitud y la cotización comercial. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C02 | La cotización deberá encontrarse vigente al momento de la evaluación. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C03 | Los productos y cantidades cotizados deberán corresponder con los solicitados. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C04 | El total cotizado no deberá exceder el presupuesto solicitado. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C05 | Las cantidades y precios unitarios deberán ser mayores que cero. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C06 | Los subtotales y totales deberán ser aritméticamente consistentes. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |
| RN-C07 | El proveedor deberá estar identificado mediante los datos documentales requeridos. | Obligatorio | MOD-06 | PH-03; IMP-016 | TC-07, TC-09; T-IMP-016 | CA-IMP-016 |

### 17.5. Alcance excluido y estados

MOD-13/RF-034–035: exportaciones PDF/Excel P2; MOD-14: chatbot/Function Calling conversacional P2. No se condiciona release a configurador dinámico, firma digital certificada, SUNAT, ERP real, Orchestrator, móvil, multiempresa, pagos, cloud, RAG o base vectorial. cAdvisor opcional.

| Estado público | Unidad | Prueba |
|---|---|---|
| Borrador | IMP-010/012 | TC-03 |
| Presentado | IMP-013 | TC-12/14 |
| En procesamiento IA | IMP-013/014 | TC-06/10/12 |
| En evaluación | IMP-017/018 | TC-06–09 |
| Observado | IMP-019/020 | TC-14 |
| Aprobado | IMP-019 | TC-15 |
| Rechazado | IMP-019/020 | TC-15 |
| Pendiente de registro | IMP-022 | TC-16/18 |
| Registro en proceso | IMP-022/023 | TC-16/17 |
| Registrado | IMP-022/023 | TC-16 |
| Error RPA | IMP-022/023 | TC-17 |

Error IA, estado de correo y estado de trabajo son datos independientes propuestos, no nuevos estados administrativos.


