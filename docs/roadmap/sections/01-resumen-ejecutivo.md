## 1. Resumen ejecutivo

DocuFlow AI moderniza la recepción, validación, revisión y registro de dos trámites empresariales ficticios: DF-01 (reembolso de gastos, Finanzas) y DF-02 (adquisición de bienes, Compras). El desarrollo seguirá un monolito modular FastAPI/SQLite, React/TypeScript y servicios complementarios: Gemini multimodal, robot atendido UiPath sobre Windows, portal legacy independiente, n8n/SMTP real y Prometheus/Grafana. No se desarrollará un chatbot ni un SaaS multiempresa. El backend conserva la autoridad sobre reglas, permisos, estados y auditoría; la IA interpreta documentos y redacta observaciones, pero el evaluador decide.

El roadmap contiene nueve fases, 35 unidades y nueve gates; la numeración es estable. Cada unidad podrá transformarse posteriormente en un prompt independiente. Se construirá por cortes verticales: entorno mínimo → recepción de ambos trámites → análisis y validación → decisión humana → registro y comunicación reales → observabilidad → validación y liberación. Las tareas de infraestructura, pruebas, seguridad y documentación se inician temprano.

Cobertura normativa: 12 módulos P0/P1 (MOD-01–12), 33 RF obligatorios (RF-001–033), 18 RNF y 35 reglas (20 generales, 8 de reembolso, 7 de adquisición). MOD-13/14 y RF-034/035 son P2 y no bloquean la liberación. No se omiten P1 para declarar el MVP completo. Los estados e indicadores de la especificación se conservan.

**Límite de viabilidad:** dos días es una restricción exigente, no una garantía. El roadmap completo exige integración real, credenciales, al menos dos implementadores y pruebas. La estrategia de contingencia es presentar el último incremento validado y reportar los faltantes; nunca llamar al prototipo parcial MVP 1.0 completo. No se ha inspeccionado ningún repositorio ni ejecutado los servicios; todos los estados iniciales se basan en esta ausencia de evidencia.

