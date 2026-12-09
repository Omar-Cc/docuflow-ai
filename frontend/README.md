# Frontend — DocuFlow AI (`AGY-02 — Frontend & Integration`)

- **Estado:** Estructura base y convenciones de formato preparadas en `IMP-004` (sin aplicación Vite ni lockfile verificado todavía).
- **Unidad de inicialización:** `IMP-006 — Fundamentos frontend y Design System`.
- **Contratos obligatorios:** [manifest-v1.0.0.json](../docs/contracts/manifest-v1.0.0.json), [openapi.yaml](../docs/contracts/openapi.yaml) (`v1.0.0`, 31 operaciones), [authorization-matrix.md](../docs/domain/authorization-matrix.md), [state-machine.md](../docs/domain/state-machine.md).
- **Stack autorizado (D15):** React, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Router, TanStack Query (polling acotado, sin WebSockets), React Hook Form, Zod, React-PDF, Recharts, Vitest, Testing Library, ESLint, Prettier.
- **Estrategia de lockfile:** `pnpm-lock.yaml` reproducible generado y verificado en `IMP-006`.
- **Reglas clave:**
  - Consumir únicamente parámetros públicos (`API_PUBLIC_BASE_URL` / variables públicas no sensibles); **jamás** exponer tokens técnicos, llaves API ni secretos con prefijos `VITE_`.
  - Mantener JWT en memoria (D03, vigencia 15 min, sin refresh token); logout limpia memoria y caché de TanStack Query.
  - Respetar `ETag` / `If-Match` (`412` / `428`), los 11 estados públicos y el flujo de borrador `RF-005` con `E01` diferida y `E02` (`GET /api/v1/expedients/{id}/documents`) activa.
  - Marcar explícitamente todo fixture local como mock; ningún mock se declara como integración real.
