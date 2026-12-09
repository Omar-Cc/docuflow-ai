# D15 — Catálogo tecnológico autorizado

| Campo | Registro |
|---|---|
| Identificador | D15 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D15. Decisión adicional aprobada en IMP-001.3. |

## Contexto

La especificación establece un stack base y el roadmap enumera herramientas adicionales. El responsable ahora ha autorizado un catálogo explícito. El router autorizado difiere del sugerido en el roadmap.

## Evidencia normativa

Word §§1, 3, 4, 7, 10, 13–16, figura 1. Roadmap §3 y fichas IMP-005/006. Decisión adicional a las once originales.

## Decisión

| Área | Tecnologías autorizadas |
|---|---|
| Frontend | React, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Router, TanStack Query, React Hook Form, Zod, React-PDF y Recharts. |
| Backend | Python, FastAPI, Uvicorn, Pydantic, Pydantic Settings, SQLAlchemy, Alembic, SQLite y HTTPX. |
| Seguridad | PyJWT, argon2-cffi, JWT y RBAC. |
| Procesamiento documental e IA | Google Gemini API, google-genai, PyMuPDF y Pillow. |
| Automatización | UiPath, n8n y SMTP. |
| Testing | Pytest, Vitest, Testing Library y Playwright. |
| Calidad | Ruff, ESLint, Prettier, Trivy y Dependabot. |
| DevOps | Git, GitHub, GitHub Actions, GHCR, Docker y Docker Compose. |
| Observabilidad | Prometheus, prometheus-client, Grafana y cAdvisor opcional. |

## Alternativas consideradas

React Router, sugerido por el roadmap, o elegir dependencias significativas fuera del catálogo por conveniencia.

## Consecuencias positivas

Las unidades disponen de un catálogo explícito y pueden adoptar las herramientas cuando tengan un uso previsto.

## Consecuencias negativas

Las versiones, licencias y compatibilidad requieren comprobación. La diferencia de router debe trasladarse a la planificación aplicable.

## Restricciones

Adoptar según necesidad. Las nuevas dependencias significativas y sustituciones requieren aprobación expresa. D08 rige la topología y D10 las condiciones de PyMuPDF.

## Requisitos relacionados

RNF-004, RNF-005, RNF-008, RNF-009, RNF-014, RNF-017. RF-010, RF-021, RF-024, RF-025, RF-031, RF-032.

## Unidades dependientes

IMP-002, IMP-003, IMP-004, IMP-005, IMP-006, IMP-007, IMP-014, IMP-031, IMP-032, IMP-033.

## Parámetros pendientes

Seleccionar versiones con evidencia de preflight, compatibilidad, licenciamiento y pruebas en la unidad correspondiente.

## Verificaciones requeridas

IMP-003 registra ambiente y capacidades observadas. Las unidades responsables verifican compatibilidad y pruebas antes de fijar o incorporar versiones.

## Criterios de reconsideración

Incompatibilidad, indisponibilidad o restricción de licencia demostrada. Cualquier sustitución requiere autorización expresa.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
