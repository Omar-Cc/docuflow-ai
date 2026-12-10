# Third-Party Notices & Licensing Obligations (DocuFlow AI)

> **Aviso importante:** Este documento registra las obligaciones técnicas y documentales identificadas bajo los ADR aprobados (en especial [D10](docs/architecture/adr/d10-licencia-pymupdf.md) y [D15](docs/architecture/adr/d15-stack-tecnologico.md)). **No constituye asesoría legal ni certifica cumplimiento jurídico definitivo.**

## 1. PyMuPDF (GNU AGPL v3 — ADR D10)

- **Componente autorizado:** `pymupdf` `2.2` (bindings Python para MuPDF `1.28.6`; API vigente `import pymupdf`).
- **Alcance autorizado por D10:** uso académico, local, no comercial, en repositorio privado y destinado a archivarse tras la presentación y evaluación del proyecto.
- **Estado actual (`IMP-005`, verificado en artefacto instalado en `.venv` local y fijado en `backend/uv.lock`):**
  - **Versión exacta instalada:** `pymupdf==2.2`
  - **Campo `License` en `METADATA` y `COPYING`:** `Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License` (D10 autoriza exclusivamente la vía **GNU AGPL v3**).
  - **Textos de licencia conservados en el repositorio:**
    - [backend/licenses/PYMUPDF-COPYING.txt](backend/licenses/PYMUPDF-COPYING.txt) (copia literal de `pymupdf-2.2.dist-info/COPYING`, 64 bytes)
    - [backend/licenses/GNU_AFFERO_GPL_3.0.txt](backend/licenses/GNU_AFFERO_GPL_3.0.txt) (copia literal de `pymupdf-2.2.dist-info/licenses/GNU_AFFERO_GPL_3.0.txt`, 34 520 bytes)
  - **Wheels y hashes SHA-256 registrados en `backend/uv.lock`:**
    - `pymupdf-2.2-cp311-abi3-win_amd64.whl` — `sha256:c22e081d07d4b5596ca11c4fda6c8a6bd882205cebe956e063796672374a5e76` (verificado instalado en `DEV` Windows Python 3.13.14)
    - `pymupdf-2.2-cp311-abi3-manylinux_2_28_x86_64.whl` — `sha256:62f4e616192d86419f94ce59c9de498e5f735c682908488c1305f4acec8b0dc0` (objetivo Linux x86_64 Docker)
    - `pymupdf-2.2-cp311-abi3-manylinux_2_28_aarch64.whl` — `sha256:c682ff3c7a3ee82364409590f970e66a208774564c6bec642c699797351824b7`
    - `pymupdf-2.2-cp311-abi3-macosx_11_0_arm64.whl` — `sha256:bc54f498f0b0cb0f8c082c0171705369bcc0b4d9856810704cfdc1e31b7c9013`
  - **Paquetes puente transitivos declarados por `pymupdf==2.2`:** `pymupdf_layout==2.2` (`sha256:098d17df7d7904fe1454a7d605539fd1d9098b876fd881b922fd9f8367245d5c`) y `pymupdf4llm==2.2` (`sha256:0e453094d318c5b21cd86ff328383b217d432b8b5c22869adbea823ea2303c27`). Su `METADATA` indica expresamente que son paquetes vacíos requeridos por `pymupdf 2.x` para evitar un bug de actualización de `pip` desde `1.x`, sin código propio ni licencia adicional separada (todo el código reside en `pymupdf==2.2`).

### Obligaciones obligatorias antes de distribuir código o imágenes que incorporen PyMuPDF (GATE-01 / IMP-005 / IMP-007 / IMP-033)

1. **Inspección del artefacto efectivo (`IMP-005` en Windows `DEV` e `IMP-007` en Linux CI / contenedor `INT/E2E` — completada):** versión exacta (`2.2`), wheels `cp311-abi3` (`win_amd64` y `manylinux_2_28_x86_64`), SHA-256, `METADATA` y textos íntegros (`PYMUPDF-COPYING.txt` y `GNU_AFFERO_GPL_3.0.txt`) verificados y conservados en el repositorio.
2. **Conservación de avisos en contenedores (`IMP-007` — verificado en CI Linux e `INT/E2E`):** `deploy/docker/backend.Dockerfile` copia explícitamente `THIRD_PARTY_NOTICES.md` (`/app/THIRD_PARTY_NOTICES.md`) y `backend/licenses/` (`/app/backend/licenses/`), con allow-list explícito en `deploy/docker/backend.Dockerfile.dockerignore`. **No se publican ni distribuyen imágenes en GHCR durante `IMP-007`** (publicación diferida a `IMP-033` tras verificación integral de obligaciones D10).
3. **Acceso al código fuente correspondiente (AGPL v3 §§4–6):** toda entrega al equipo o docente (repositorio privado o imagen privada en GHCR) debe garantizar acceso al código fuente completo correspondiente y a los avisos exigidos por GNU AGPL v3. No distribuir imágenes mientras existan obligaciones abiertas.
4. **Uso por red (AGPL v3 §13):** mantener el uso estrictamente local/académico y revisar §13 antes de habilitar cualquier acceso remoto por red sobre una versión modificada.
5. **Escalamiento:** si se detecta cualquier incompatibilidad antes de distribuir código o imágenes, detener la distribución y elevar al responsable; no sustituir PyMuPDF silenciosamente.

### Aprobación humana expresa de D10 (`IMP-007.3` — 2026-12-09)

Declaración literal del responsable del proyecto registrada para `GATE-01` (sin modificar el ADR histórico [D10](docs/architecture/adr/d10-licencia-pymupdf.md)):

> "Apruebo la revisión técnica de D10 correspondiente a PyMuPDF 2.2 bajo GNU AGPL v3.
>
> Acepto mantener el proyecto bajo las condiciones académicas definidas, conservar los avisos y textos de licencia, garantizar el acceso al código fuente correspondiente y cumplir las obligaciones aplicables antes de distribuir el software o sus imágenes.
>
> Esta aceptación no constituye una certificación jurídica definitiva ni elimina las obligaciones pendientes de GATE-07, IMP-033 e IMP-035."

## 2. Otras dependencias del stack autorizado (D15 / D16)

### 2.1 Backend (`backend/uv.lock` — verificado en `IMP-005` / `IMP-008` / `IMP-011`, Python 3.13.14)

| Paquete | Versión | Licencia declarada en `METADATA` | Rol |
|---|---:|---|---|
| `fastapi` | `0.166.0` | MIT | Framework HTTP (directa) |
| `uvicorn` | `0.56.0` | BSD-3-Clause | Servidor ASGI (directa) |
| `pydantic` | `2.14.4` | MIT | Validación y esquemas (directa) |
| `pydantic-settings` | `2.16.4` | MIT | Configuración tipada (directa) |
| `SQLAlchemy` | `2.1.10` | MIT | ORM y persistencia (directa) |
| `alembic` | `1.20.1` | MIT | Migraciones de esquema (directa) |
| `pyjwt` | `2.15.1` | MIT | Emisión y validación JWT HS256 D03/D15 (directa, `IMP-008`) |
| `argon2-cffi` | `25.1.0` | MIT | Hashing Argon2id de contraseñas D03/D15 (directa, `IMP-008`) |
| `httpx` | `0.29.0` | BSD-3-Clause | Cliente HTTP y `TestClient` (directa) |
| `prometheus-client` | `0.26.0` | Apache-2.0 AND BSD-2-Clause | Hooks de métricas (directa) |
| `pymupdf` | `2.2` | Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License | Procesamiento PDF bajo D10 (directa) |
| `pillow` | `13.0.0` | MIT-CMU | Validación de imágenes JPEG/PNG bajo D15 (directa, `IMP-011`) |
| `python-multipart` | `0.0.34` | Apache-2.0 | Parser streaming `multipart/form-data` requerido por FastAPI (directa, `IMP-011`) |
| `tzdata` | `2026.6` | Apache-2.0 | Base IANA para `zoneinfo` en Windows (directa condicional `win32`) |
| `pytest` | `9.2.0` | MIT | Suite de pruebas (dev) |
| `ruff` | `0.17.6` | MIT | Linter y formateador (dev) |
| Transitivas directas de runtime/dev | varias | MIT, MIT-0 (`cffi==2.1.1`), BSD-2-Clause, BSD-3-Clause (`pycparser==3.12`), Apache-2.0, PSF-2.0, MPL-2.0 (`certifi==2026.11.20`), multi-licencia permisiva (`numpy==2.5.5`) | Ver `backend/uv.lock` (`starlette`, `anyio`, `pydantic-core`, `argon2-cffi-bindings`, `cffi`, `pycparser`, `Mako`, `MarkupSafe`, `httpcore`, `h11`, `idna`, `certifi`, `click`, `colorama`, `python-dotenv`, `annotated-doc`, `annotated-types`, `typing-extensions`, `typing-inspection`, `PyYAML`, `networkx`, `numpy`, `onnxruntime`, `flatbuffers`, `protobuf`, `psutil`, `tabulate`, `opentelemetry-api`, `iniconfig`, `packaging`, `pluggy`, `Pygments`, más los stubs vacíos `pymupdf_layout==2.2` y `pymupdf4llm==2.2`). |

### 2.2 Frontend (`frontend/pnpm-lock.yaml` — verificado en `IMP-006` / `IMP-007`, Node 24.15.0 / pnpm 12.21.0)

| Paquete | Versión | Licencia declarada en `package.json` | Rol |
|---|---:|---|---|
| `react`, `react-dom`, `react-is` | `19.3.1` | MIT | Núcleo UI React 19 (directa) |
| `@tanstack/react-router` | `1.171.0` | MIT | Enrutamiento SPA tipado (directa, D15) |
| `@tanstack/react-query` | `5.108.7` | MIT | Caché y estado servidor (directa, D15) |
| `react-hook-form` | `7.93.0` | MIT | Formularios controlados (directa, D15) |
| `@hookform/resolvers` | `7.0.13` | MIT | Adaptador Zod para formularios (directa; única excepción acotada en `minimumReleaseAgeExclude`) |
| `zod` | `4.6.7` | MIT | Validación contractual OpenAPI v1.0.0 (directa, D15) |
| `react-pdf` | `11.1.0` | MIT | Visor PDF documental (directa, D15) |
| `pdfjs-dist` | `6.5.438` | Apache-2.0 | Worker PDF local empaquetado por Vite (directa, D15) |
| `recharts` | `3.11.3` | MIT | Gráficos declarativos (directa, D15) |
| `radix-ui` | `1.8.4` | MIT | Primitivos accesibles shadcn/ui (directa, D15) |
| `lucide-react` | `1.89.0` | ISC | Iconografía UI (directa) |
| `class-variance-authority` | `0.7.1` | Apache-2.0 | Variantes de componentes UI (directa) |
| `clsx`, `tailwind-merge` | `2.1.1`, `3.7.3` | MIT | Utilidades de clases CSS (directa) |
| `vite`, `@vitejs/plugin-react`, `tailwindcss`, `@tailwindcss/vite`, `vitest`, `jsdom`, `@testing-library/*`, `eslint*`, `prettier`, `globals`, `@types/*` | varias | MIT | Toolchain de build, pruebas y calidad (dev) |
| `typescript` | `5.9.3` | Apache-2.0 | Compilador TypeScript estricto (dev) |

> **Nota:** El inventario de dependencias transitivas del lockfile (`frontend/pnpm-lock.yaml`) se revisará adicionalmente en `GATE-01` / `GATE-07` junto con el escaneo automatizado planificado para `IMP-031`/`IMP-033`. Ningún escaneo automático sustituye la verificación de cumplimiento aplicable.

## Referencias

- [ADR D10 — Licencia de PyMuPDF](docs/architecture/adr/d10-licencia-pymupdf.md)
- [ADR D15 — Stack tecnológico](docs/architecture/adr/d15-stack-tecnologico.md)
- [Evidencia PF-25 / PyMuPDF 2.2](docs/evidence/IMP-003/pymupdf-d10.md)
