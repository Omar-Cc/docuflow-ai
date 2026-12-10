# Frontend — DocuFlow AI (`AGY-02 — Frontend & Integration`)

- **Estado:** Fundación ejecutable implementada en `IMP-006` (modo `MOCK / DESARROLLO`, sin integración viva con FastAPI ni proveedores externos).
- **Contratos consumidos:** [manifest-v1.0.0.json](../docs/contracts/manifest-v1.0.0.json), [openapi.yaml](../docs/contracts/openapi.yaml) (`v1.0.0`, 31 operaciones totales; `E01` diferida; `E02–E09` activas), [authorization-matrix.md](../docs/domain/authorization-matrix.md), [state-machine.md](../docs/domain/state-machine.md).
- **Stack autorizado (D15):** React 19, Vite 8, TypeScript 5.9 (strict), Tailwind CSS 4, shadcn/ui (`radix-ui`), TanStack Router, TanStack Query, React Hook Form, Zod 4, React-PDF (`pdfjs-dist` worker local empaquetado), Recharts, Vitest, Testing Library, ESLint 10, Prettier 3.
- **Gestor y lockfile:** `pnpm` con `pnpm-lock.yaml` reproducible.

## Comandos locales (desde `frontend/`)

```powershell
pnpm install --frozen-lockfile
pnpm dev            # http://127.0.0.1:5173
pnpm typecheck      # tsc -b --noEmit
pnpm test           # vitest run
pnpm lint           # eslint .
pnpm format:check   # prettier --check .
pnpm build          # tsc -b && vite build
```

## Estructura modular

- `src/config/` — Configuración pública (`API_PUBLIC_BASE_URL`, sin secretos `VITE_*`) y mapa de navegación por rol.
- `src/styles/` — Design tokens semánticos (`tokens.css`) y base Tailwind v4 (`globals.css`).
- `src/types/` y `src/schemas/` — Tipos TypeScript y validadores Zod estrictos sobre OpenAPI `v1.0.0`.
- `src/api/` — Cliente HTTP tipado (`ETag`/`If-Match`, `Idempotency-Key`, `AbortSignal`, errores contractuales, JWT en memoria RAM conforme D03) y fábrica de `QueryClient`.
- `src/components/ui/` — 15 primitivos shadcn/ui (+ `Label`).
- `src/components/shared/` — `PageHeader`, `Breadcrumbs`, `StatusBadge` (11 estados), `EmptyState`, `LoadingState`, `ErrorState`, `ConfirmActionDialog`, `DataTable`, `MockModeBanner`, `RoleGuard`, `PdfPreviewFrame`, `MetricsOverviewChart`.
- `src/layouts/` y `src/routes/` — `AppShell` responsive y árbol de rutas TanStack Router.
- `src/features/` — Vistas de fundación y placeholders explícitos (`IMP-009`, `IMP-012`, `IMP-018`, `IMP-020`, `IMP-026`, `IMP-027`, `IMP-028`) + catálogo `/design-system`.
- `src/fixtures/` — Fixtures sintéticos `MOCK / DESARROLLO` (sin PII real).
- `src/test/` — Pruebas Vitest + Testing Library (cliente API, Design System/accesibilidad, navegación y RBAC).

## Reglas de seguridad vigentes

- Nunca almacenar JWT en `localStorage` ni `sessionStorage` (D03: token en memoria RAM de 15 min, sin refresh; logout y cambio de rol limpian RAM y caché de TanStack Query).
- Jamás inyectar secretos (`RESEND_API_KEY`, `GEMINI_API_KEY`, `UIPATH_API_TOKEN`, `N8N_API_TOKEN`, etc.) ni variables `VITE_*` sensibles.
- Toda vista o fixture sin backend real permanece marcada explícitamente como `MOCK / DESARROLLO`.
