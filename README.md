# DocuFlow AI — paquete documental de arranque

Este paquete contiene el roadmap recibido sin cambios, 58 fragmentos literales (35 fichas de implementación, 22 secciones numeradas y el preámbulo), el Word original disponible, un índice, un manifiesto y una propuesta de AGENTS.md. No hay código de aplicación ni se han aprobado ADR o gates.

## Uso

1. Extrae la carpeta `docuflow-ai-bootstrap/` y ábrela en Codex como espacio de trabajo. Puedes cambiar el nombre de la carpeta exterior.
2. Verifica `python scripts/verify_roadmap.py` (en Windows también `py -3 scripts/verify_roadmap.py`).
3. Revisa y autoriza `AGENTS.md` como protocolo inicial; lee `docs/roadmap/INDEX.md`.
4. Usa `START-IMP-001.md` como primer prompt; el agente deberá presentar decisiones pendientes para aprobación, no programar. IMP-003 es paralelo con autorización humana.
5. La estructura definitiva, Git, convenciones y demás documentación se consolidarán según IMP-004. No se ha adelantado esa implementación.

## Fuentes y limitaciones

- `docs/roadmap/master-development-roadmap.md`: copia byte a byte del Markdown adjunto `DocuFlow_AI_Master_Development_Roadmap_E2E(1).md`.
- `docs/source/Info del proyecto.docx`: copia byte a byte del Word adjunto anteriormente. El roadmap cita `DocuFlow_AI_Especificacion_del_Proyecto.docx` y `Texto pegado(20261207-160629).txt`; no se pudo verificar identidad binaria con el primero y el segundo no está incluido. No asumir que son equivalentes o reconstruir el TXT.
- Las secciones y fichas se reconstruyen en el orden de `docs/roadmap/manifest.json` con igualdad exacta al Markdown original. No se resumieron, corrigieron ni completaron huecos. INDEX, AGENTS, README, START y el verificador son auxiliares nuevos; no son decisiones del producto ni evidencias de ejecución.
- Las propuestas D01–D11 siguen pendientes; todos los estados reflejan la fuente y no una inspección de infraestructura o de código. El paquete no valida la viabilidad ni resuelve incoherencias del roadmap.
