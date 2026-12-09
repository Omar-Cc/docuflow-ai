# Primer prompt para Codex (propuesto)

Actúa como Senior Software Architect y Technical Lead de DocuFlow AI. Trabaja exclusivamente en el análisis inicial de IMP-001 — Consolidación del alcance y ADR bloqueantes.

Lee y aplica AGENTS.md. Ejecuta el verificador de integridad, inspecciona la carpeta y el estado real de Git si existe, consulta docs/roadmap/INDEX.md, la ficha docs/roadmap/units/PH-00/IMP-001.md, las secciones §2–4, §9, §14–15 y §17, y la especificación Word original con sus diagramas relevantes. Si una fuente no puede inspeccionarse, indícalo antes de resolver decisiones que dependan de ella.

Realiza una revisión no destructiva. Presenta D01–D11 por separado con: ID, evidencia exacta de la fuente, problema, propuesta del roadmap, alternativas viables, recomendación justificada, consecuencias, dependencias afectadas y estado pendiente de aprobación. Distingue requisitos establecidos, propuestas y aspectos no especificados. Señala contradicciones adicionales sin resolverlas unilateralmente. No supongas que los nombres de archivo referidos en el roadmap corresponden a documentos no verificados.

No escribas código, no crees contratos definitivos, no marques decisiones aprobadas, no inicialices infraestructura ni avances a IMP-002 o IMP-004. No ejecutes preflight externo sin autorización. Entrega el análisis y preguntas de decisión para aprobación humana, junto con limitaciones y próximos pasos. No declares IMP-001 completada ni GATE-00 superado. Después de la aprobación explícita, registra las decisiones siguiendo la especificación y el roadmap.
