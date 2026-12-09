# AGENTS.md — Bootstrap documental (propuesta para aprobación humana)

Estas instrucciones operativas se prepararon para el arranque. No certifican IMP-004 ni modifican requisitos. Solicita aprobación humana si una regla de este archivo entra en conflicto con la fuente.

## Autoridad y alcance

- La especificación funcional/técnica original en `docs/source/Info del proyecto.docx` y los ADR explícitamente aprobados constituyen la autoridad normativa. El roadmap íntegro de `docs/roadmap/master-development-roadmap.md` es una propuesta de planificación; las fichas y secciones son copias literales de esa propuesta, no autorizaciones adicionales.
- El roadmap nombra una especificación con otro nombre de archivo y un TXT de instrucciones que no acompaña este paquete. La copia Word incluida es la que se adjuntó en la conversación; no presupongas equivalencia de hashes con el nombre citado ni contenido del TXT ausente. Solicita el original referido si la comparación es necesaria.
- D01–D11 y los contratos adicionales de §3 no están aprobados por el hecho de aparecer en el roadmap. Registra decisiones y aprobación explícita, con fecha, responsable y evidencia; silencio, conveniencia técnica o un test verde no equivalen a aprobación.
- Si hay contradicción, requisito faltante, cambio de alcance, arquitectura, contrato o regla de negocio, no elijas una interpretación silenciosamente. Identifica fuente exacta (archivo, sección, ID), impacto, alternativas y recomendación; espera decisión humana para ejecutar el trabajo afectado. Puedes continuar solo trabajo independiente autorizado.
- No inventes endpoints, estados, permisos, entidades, requisitos, credenciales, resultados, ni funcionalidades. Las decisiones locales de implementación permitidas por contratos aprobados deben quedar documentadas si afectan comportamiento, seguridad o mantenibilidad. No cambies stack ni introduzcas dependencias significativas sin autorización.

## Lectura bajo demanda y entrada

1. Lee `docs/roadmap/INDEX.md` y las secciones 00, 03, 04, 09, 14 y 15 para establecer estado, autoridad, dependencias y controles.
2. Lee la ficha `docs/roadmap/units/PH-xx/IMP-xxx.md` asignada, §7 y §21 en lo pertinente; verifica sus dependencias contra §9 y su gate contra §15. Consulta §17 para los RF/RNF/RN/MOD y §18–19 si aplican pruebas o métricas.
3. Lee los apartados normativos correspondientes de la especificación Word, incluidos diagramas relevantes, los ADR aprobados, los contratos, el estado y los handoffs existentes. Si no puedes leer el documento Word o una figura, declara la limitación y pide la fuente accesible; no completes huecos con supuestos. Usa el documento íntegro para contrastar dudas, referencias o discrepancias.
4. Inspecciona el repositorio y, si existe, rama, SHA, `git status`, pruebas y evidencias. No asumas que un archivo, un servicio, una dependencia o una aprobación existe. Si aún no hay Git ni contratos, informa el estado real.
5. Antes de editar, informa objetivo, archivos previstos, dependencias, hallazgos, decisiones pendientes y límites de la unidad. Ejecuta solo la unidad autorizada; no adelantes trabajo de otras unidades ni sobrescribas cambios ajenos. Mocks únicamente bajo contrato aprobado, identificados como tales.

## Integridad, seguridad y reporte

- Ejecuta `python scripts/verify_roadmap.py` antes de trabajar sobre este paquete. Los fragmentos, manifiesto y snapshot no se editan por separado. Los cambios aprobados a la planificación deben generar una nueva revisión versionada y fragmentos derivados con nueva verificación; conservar baseline. Registra ADR y cambios de alcance por separado.
- No expongas ni solicites pegar secretos en chat o Git. No utilices datos personales reales en pruebas. No ejecutes servicios externos, envíos SMTP, cambios remotos, ni operaciones destructivas fuera de autorización expresa.
- Reporta alcance realizado/excluido, archivos, decisiones, comandos, pruebas y resultados observados (mock/real/no ejecutada), evidencia, SHA/PR si existe, limitaciones, bloqueos y siguiente paso. No marques integrado o verificado sin las evidencias y revisión exigidas por §14–15.

## Arranque actual

La primera tarea es IMP-001 (análisis de alcance y ADR para aprobación humana). IMP-003 puede prepararse en paralelo mediante preflight autorizado. IMP-002 depende de IMP-001. No iniciar código fuente, crear contratos definitivos ni ejecutar IMP-004 anticipadamente. Este paquete es una carpeta documental, no un repositorio inicializado ni un MVP implementado.
