# Guía Congelada de Selectores y Campos — Portal Legacy SIGA-Doc (`IMP-021`)

Este documento congela los selectores HTML y campos del portal legacy simulado (`http://127.0.0.1:8081`) consumidos por el robot atendido **UiPath (`IMP-023`)** sobre Google Chrome.

- **Título fijo de ventana Chrome:** `Portal Legacy Administrativo — SIGA-Doc`
- **Selector raíz de navegador (`ScopeSelectorArgument`):**
  ```xml
  <html app='chrome.exe' title='Portal Legacy Administrativo — SIGA-Doc' />
  ```

---

## 1. Panel de Consulta / Conciliación (`GET /?q=<expedientCode>`)

Utilizado siempre **antes de registrar** (tanto en modo `RECONCILE` como para prevenir duplicados en `REGISTER`).

| Elemento | Tag | Selector estable UiPath (`FullSelectorArgument`) | `data-testid` | Propósito / Valores esperados |
|---|---|---|---|---|
| Campo de búsqueda | `INPUT` | `<webctrl id='search-expedient-code' tag='INPUT' />` | `search-expedient-code` | Ingresar `snapshot.expedientCode` (ej. `EXP-2026-000001`). |
| Botón Consultar | `BUTTON` | `<webctrl id='btn-search' tag='BUTTON' />` | `btn-search` | Ejecuta consulta `GET /?q=...`. |
| Estado de consulta | `OUTPUT` | `<webctrl id='search-status' tag='OUTPUT' />` | `search-status` | Valores exactos: `IDLE` \| `FOUND` \| `NOT_FOUND`. |
| Expediente encontrado | `SPAN` | `<webctrl id='search-result-expedient-code' tag='SPAN' />` | `search-result-expedient-code` | Código exacto `portalExpedientCode` cuando `FOUND`. |
| Código externo recuperado | `SPAN` | `<webctrl id='search-result-external-code' tag='SPAN' />` | `search-result-external-code` | Código externo original `LEG-YYYY-NNNNNN` cuando `FOUND`. |
| Fecha confirmación UTC | `SPAN` | `<webctrl id='search-result-confirmed-at' tag='SPAN' />` | `search-result-confirmed-at` | Timestamp UTC ISO-8601 (`YYYY-MM-DDTHH:MM:SSZ`) cuando `FOUND`. |

---

## 2. Panel de Registro de Expediente (`POST /register`)

Mapeo directo desde `RpaClaim.snapshot` (`docs/contracts/rpa-contract.md`, `openapi.yaml v1.0.0`).

| Campo en `RpaClaim.snapshot` | Campo HTML (`name`) | Tag | Selector estable UiPath (`FullSelectorArgument`) | Formato esperado |
|---|---|---|---|---|
| `snapshot.expedientCode` | `expedient_code` | `INPUT` | `<webctrl id='reg-expedient-code' tag='INPUT' />` | Código único (ej. `EXP-2026-000001`). |
| `snapshot.procedureCode` | `procedure_code` | `SELECT` | `<webctrl id='reg-procedure-code' tag='SELECT' />` | `DF-01` (`DF-01 — Reembolso de gastos`) o `DF-02` (`DF-02 — Solicitud de adquisición`). |
| `snapshot.approvedAmountMinor` | `approved_amount` | `INPUT` | `<webctrl id='reg-amount' tag='INPUT' />` | Decimal en soles (`approvedAmountMinor / 100.0`, 2 decimales con punto, ej. `350.00`). Vacío si es `null`. |
| `snapshot.currency` | `currency` | `SELECT` | `<webctrl id='reg-currency' tag='SELECT' />` | `PEN` (`PEN — Sol peruano`). |
| `snapshot.approvedAt` | `approved_at` | `INPUT` | `<webctrl id='reg-approved-at' tag='INPUT' />` | Timestamp UTC ISO-8601 (ej. `2026-12-11T06:00:00Z`). |
| `snapshot.reviewId` | `review_id` | `INPUT` | `<webctrl id='reg-review-id' tag='INPUT' />` | UUID de la evaluación humana aprobada. |
| `snapshot.revisionId` | `revision_id` | `INPUT` | `<webctrl id='reg-revision-id' tag='INPUT' />` | UUID de la revisión aprobada. |
| `snapshot.jobId` | `job_id` | `INPUT` | `<webctrl id='reg-job-id' tag='INPUT' />` | UUID de la tarea RPA. |
| Botón Registrar | — | `BUTTON` | `<webctrl id='btn-register' tag='BUTTON' />` | Envía formulario `POST /register`. |

---

## 3. Panel de Confirmación Observable (post `POST /register`)

| Elemento | Tag | Selector estable UiPath (`FullSelectorArgument`) | `data-testid` | Propósito / Valores esperados |
|---|---|---|---|---|
| Estado de confirmación | `OUTPUT` | `<webctrl id='confirm-status' tag='OUTPUT' />` | `confirm-status` | `IDLE` \| `REGISTERED` \| `DUPLICATE` \| `VALIDATION_ERROR`. |
| Expediente confirmado | `SPAN` | `<webctrl id='confirm-expedient-code' tag='SPAN' />` | `confirm-expedient-code` | Debe coincidir exactamente con `snapshot.expedientCode`. |
| Código externo asignado | `SPAN` | `<webctrl id='confirm-external-code' tag='SPAN' />` | `confirm-external-code` | Formato `LEG-YYYY-NNNNNN` (nuevo si `REGISTERED`, original si `DUPLICATE`). |
| Fecha confirmación UTC | `SPAN` | `<webctrl id='confirm-confirmed-at' tag='SPAN' />` | `confirm-confirmed-at` | Timestamp UTC ISO-8601 para `confirmation.confirmedAt`. |
| Mensaje descriptivo | `P` | `<webctrl id='confirm-message' tag='P' />` | — | Detalle legible para auditoría visual / captura. |

---

## 4. Tabla de Histórico

- Tabla: `<webctrl id='records-table' tag='TABLE' />`
- Contador total: `<webctrl id='records-count' tag='STRONG' />`
- Cada fila expone `data-expedient-code` y `data-external-code`.
