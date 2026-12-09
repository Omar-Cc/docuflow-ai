# Third-Party Notices & Licensing Obligations (DocuFlow AI)

> **Aviso importante:** Este documento registra las obligaciones técnicas y documentales identificadas bajo los ADR aprobados (en especial [D10](docs/architecture/adr/d10-licencia-pymupdf.md) y [D15](docs/architecture/adr/d15-stack-tecnologico.md)). **No constituye asesoría legal ni certifica cumplimiento jurídico definitivo.**

## 1. PyMuPDF (GNU AGPL v3 — ADR D10)

- **Componente autorizado:** `PyMuPDF` (`fitz`), candidato verificado en PyPI: serie `2.2` (`Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License`).
- **Alcance autorizado por D10:** uso académico, local, no comercial, en repositorio privado y destinado a archivarse tras la presentación y evaluación del proyecto.
- **Estado actual (IMP-004):** dependencia **aún no instalada ni empaquetada** en el repositorio ni en imágenes Docker.

### Obligaciones obligatorias antes de distribuir código o imágenes que incorporen PyMuPDF (GATE-01 / IMP-005 / IMP-007)

1. **Inspección del artefacto efectivo:** al fijar dependencias en `IMP-005`, registrar la versión exacta instalada, el nombre del wheel (`cp311-abi3` u otro), su SHA-256, el campo `License` de `METADATA` y el texto íntegro de licencia (`COPYING` / GNU AGPL v3) incluido en el paquete.
2. **Conservación de avisos:** copiar el texto íntegro de GNU AGPL v3 y mantener este archivo `THIRD_PARTY_NOTICES.md` en la raíz del repositorio y dentro de la imagen Docker del backend (verificando que `.dockerignore` los incluya).
3. **Acceso al código fuente correspondiente (AGPL v3 §§4–6):** toda entrega al equipo o docente (repositorio privado o imagen privada en GHCR) debe garantizar acceso al código fuente completo correspondiente y a los avisos exigidos por GNU AGPL v3.
4. **Uso por red (AGPL v3 §13):** mantener el uso estrictamente local/académico y revisar §13 antes de habilitar cualquier acceso remoto por red sobre una versión modificada.
5. **Escalamiento:** si se detecta cualquier incompatibilidad antes de distribuir código o imágenes, detener la distribución y elevar al responsable; no sustituir PyMuPDF silenciosamente.

## 2. Otras dependencias del stack autorizado (D15 / D16)

El inventario detallado de licencias transitivas y directas de backend (Python/FastAPI/SQLAlchemy/Alembic/`google-genai`) y frontend (React/Vite/TypeScript/Tailwind/shadcn/ui/TanStack/Zod/React-PDF/Recharts) se completará automáticamente a partir de los lockfiles reproducibles generados en `IMP-005` e `IMP-006` y se revisará antes de `GATE-01` y `GATE-07`.

## Referencias

- [ADR D10 — Licencia de PyMuPDF](docs/architecture/adr/d10-licencia-pymupdf.md)
- [ADR D15 — Stack tecnológico](docs/architecture/adr/d15-stack-tecnologico.md)
- [Evidencia PF-25 / PyMuPDF 2.2](docs/evidence/IMP-003/pymupdf-d10.md)
