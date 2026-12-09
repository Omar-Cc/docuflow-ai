# PF-25 / D10 — Revisión de PyMuPDF 2.2 y dependencia IMP-003 / GATE-00 / IMP-004

**Estado:** `NOT VERIFIED` en artefacto instalado (**revisión documental inicial de PyMuPDF 2.2 aceptada expresamente en IMP-003.5**; verificación del paquete efectivo y obligaciones AGPL trasladadas como requisito obligatorio de **GATE-01** y antes de cualquier distribución).  
**Autorización vigente:** ADR [D10](../../architecture/adr/d10-licencia-pymupdf.md) y decisión expresa IMP-003.5 autorizan mantener PyMuPDF bajo **GNU AGPL v3** exclusivamente para un proyecto académico, local, no comercial y destinado a archivarse tras su presentación. Este preflight no instala dependencias, no sustituye la biblioteca y **no certifica cumplimiento jurídico definitivo**.

## 1. Verificación directa en PyPI (`https://pypi.org/pypi/PyMuPDF/json`)

| Aspecto | Evidencia observada (2026-12-09) |
|---|---|
| Versión candidata | **`PyMuPDF 2.2`** (última serie 2.x observada: `2.0`, `2.1`, `2.2`) |
| Compatibilidad Python | `requires_python: >=3.11` (compatible con Python 3.12 en Docker y Python 3.13 en host `DEV`) |
| Wheels precompilados publicados | `cp311-abi3` para `win_amd64`, `manylinux_2_28_x86_64`, `manylinux_2_28_aarch64`, `macosx_11_0_arm64` + `pymupdf-2.2.tar.gz` (evita compilación nativa de MuPDF en Windows y Linux Docker) |
| Licencia declarada en PyPI | `Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License` (D10 autoriza la vía GNU AGPL v3) |
| Estado en el entorno actual | No instalado aún (sin código ni manifiesto de dependencias antes de IMP-004/IMP-005) |

## 2. Obligaciones y verificaciones pendientes antes de distribuir artefactos

1. **Inspección del wheel efectivo:** al fijar dependencias en IMP-004/IMP-005, registrar versión exacta, SHA-256 del artefacto instalado, contenido de `METADATA` y texto íntegro de licencia (`COPYING` / GNU AGPL v3) incluido en el paquete.
2. **Conservación de avisos:** incluir `THIRD_PARTY_NOTICES.md` y el texto completo de GNU AGPL v3 en el repositorio y dentro de la imagen Docker del backend (asegurando que `.dockerignore` no los excluya).
3. **Acceso de equipo y docente:** documentar que cualquier entrega al docente o integrante del equipo (repositorio privado o imagen privada en GHCR) mantendrá acceso al código fuente completo correspondiente y a los avisos exigidos por AGPL v3 §§4–6.
4. **Uso por red (§13):** confirmar que el uso se mantiene estrictamente local/académico y revisar §13 si se habilitara interacción remota por red sobre una versión modificada.
5. **Escalamiento:** ante cualquier incompatibilidad detectada antes de distribuir código o imágenes, reportar al responsable; no sustituir PyMuPDF silenciosamente.

## 3. Resolución aprobada para la dependencia IMP-003 ↔ GATE-00 ↔ IMP-004 (IMP-003.5)

- **Problema resuelto:** `CA-IMP-003` y `GATE-00` exigen revisión de licencia antes de abrir `IMP-004`, pero el paquete efectivo no se instala hasta `PH-01`.
- **Resolución aprobada por el responsable (2026-12-09, IMP-003.5):**
  1. **Aceptación documental en IMP-003 / GATE-00:** aceptada la revisión documental inicial de la versión candidata `PyMuPDF 2.2` conforme a D10 (licencia dual GNU AGPL v3 / comercial, `>=3.11`, wheels `cp311-abi3` Win/Linux).
  2. **Obligaciones vinculantes trasladadas a GATE-01 (IMP-004 / IMP-005 / IMP-007) y previas a cualquier distribución o publicación:**
     - Verificar el paquete realmente instalado.
     - Registrar versión exacta y hash SHA-256 del artefacto.
     - Inspeccionar licencia (`COPYING`/`METADATA`) y avisos incluidos.
     - Preparar `THIRD_PARTY_NOTICES.md` (incluido en repo e imagen Docker del backend).
     - Garantizar las obligaciones AGPL v3 aplicables al acceso y distribución académica (repositorio/imágenes privadas con código fuente correspondiente).
     - Verificar todas estas condiciones antes de publicar o distribuir código o imágenes que incorporen PyMuPDF.

[Índice IMP-003](README.md) · [Matriz PF-01 a PF-26](matriz-preflight.md)
