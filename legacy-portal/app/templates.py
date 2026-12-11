"""Classic administrative HTML templates with stable selectors for UiPath (IMP-021)."""

from __future__ import annotations

import html
from typing import Mapping

from app.db import LegacyRecord, RegisterOutcome

PAGE_TITLE = "Portal Legacy Administrativo — SIGA-Doc"

PROCEDURE_LABELS = {
    "DF-01": "DF-01 — Reembolso de gastos",
    "DF-02": "DF-02 — Solicitud de adquisición",
}


def _e(value: str | None) -> str:
    return html.escape(value or "", quote=True)


def render_portal_page(
    *,
    records: list[LegacyRecord],
    total_count: int,
    search_query: str = "",
    search_status: str = "IDLE",  # IDLE | FOUND | NOT_FOUND
    search_record: LegacyRecord | None = None,
    register_outcome: RegisterOutcome | None = None,
    form_values: Mapping[str, str] | None = None,
) -> str:
    fv = form_values or {}

    if search_status == "FOUND" and search_record is not None:
        search_badge_cls = "badge-ok"
        search_msg = (
            f"Registro encontrado: expediente {search_record.expedient_code} "
            f"confirmado con código externo {search_record.external_code}."
        )
    elif search_status == "NOT_FOUND":
        search_badge_cls = "badge-warn"
        search_msg = (
            f"No existe ningún registro previo para el código de expediente {search_query}."
        )
    else:
        search_badge_cls = "badge-neutral"
        search_msg = "Ingrese un código de expediente para consultar o conciliar antes de registrar."

    search_exp = search_record.expedient_code if search_record else ""
    search_ext = search_record.external_code if search_record else ""
    search_proc = search_record.procedure_code if search_record else ""
    search_amt = (
        f"{search_record.approved_amount} {search_record.currency}"
        if (search_record and search_record.approved_amount is not None)
        else (f"N/A ({search_record.currency})" if search_record else "")
    )
    search_conf = search_record.confirmed_at if search_record else ""

    if register_outcome is None:
        confirm_status = "IDLE"
        confirm_cls = "panel-idle"
        confirm_msg = "Sin operación de registro reciente en esta sesión."
        confirm_exp = ""
        confirm_ext = ""
        confirm_at = ""
        confirm_errors_html = ""
    else:
        confirm_status = register_outcome.status
        confirm_msg = register_outcome.message
        confirm_exp = register_outcome.record.expedient_code if register_outcome.record else ""
        confirm_ext = register_outcome.record.external_code if register_outcome.record else ""
        confirm_at = register_outcome.record.confirmed_at if register_outcome.record else ""
        if confirm_status == "REGISTERED":
            confirm_cls = "panel-success"
        elif confirm_status == "DUPLICATE":
            confirm_cls = "panel-warning"
        else:
            confirm_cls = "panel-error"
        if register_outcome.errors:
            items = "".join(f"<li>{_e(err)}</li>" for err in register_outcome.errors)
            confirm_errors_html = f'<ul id="confirm-errors" class="error-list">{items}</ul>'
        else:
            confirm_errors_html = ""

    selected_proc = fv.get("procedure_code", "DF-01")
    opt_df01 = ' selected="selected"' if selected_proc == "DF-01" else ""
    opt_df02 = ' selected="selected"' if selected_proc == "DF-02" else ""

    if records:
        rows_html = "\n".join(
            f"""
            <tr data-expedient-code="{_e(r.expedient_code)}" data-external-code="{_e(r.external_code)}">
              <td class="mono strong">{_e(r.external_code)}</td>
              <td class="mono">{_e(r.expedient_code)}</td>
              <td><span class="proc-tag proc-{_e(r.procedure_code.lower())}">{_e(r.procedure_code)}</span></td>
              <td class="mono right">{_e(r.approved_amount if r.approved_amount is not None else '—')} {_e(r.currency)}</td>
              <td class="mono small">{_e(r.approved_at)}</td>
              <td class="mono small">{_e(r.confirmed_at)}</td>
              <td class="mono tiny">{_e(r.job_id)}</td>
            </tr>
            """
            for r in records
        )
    else:
        rows_html = (
            '<tr><td colspan="7" class="empty-row">'
            "No existen expedientes registrados todavía en SIGA-Doc."
            "</td></tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{_e(PAGE_TITLE)}</title>
  <style>
    :root {{
      --navy: #1b365d;
      --navy-dark: #102440;
      --slate: #334155;
      --muted: #64748b;
      --bg: #eef2f6;
      --card: #ffffff;
      --border: #cbd5e1;
      --ok-bg: #ecfdf5;
      --ok-border: #10b981;
      --ok-text: #065f46;
      --warn-bg: #fffbeb;
      --warn-border: #f59e0b;
      --warn-text: #92400e;
      --err-bg: #fef2f2;
      --err-border: #ef4444;
      --err-text: #991b1b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
      background: var(--bg);
      color: #0f172a;
      font-size: 14px;
      line-height: 1.45;
    }}
    header {{
      background: var(--navy);
      color: #ffffff;
      border-bottom: 4px solid #c59b27;
      padding: 14px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
    }}
    header h1 {{
      margin: 0;
      font-size: 19px;
      font-weight: 700;
      letter-spacing: 0.2px;
    }}
    header .subtitle {{
      font-size: 12px;
      color: #dbeafe;
      margin-top: 2px;
    }}
    header .env-pill {{
      background: var(--navy-dark);
      border: 1px solid #475569;
      padding: 5px 10px;
      border-radius: 4px;
      font-size: 12px;
      font-family: Consolas, monospace;
    }}
    main {{
      max-width: 1180px;
      margin: 18px auto 36px;
      padding: 0 18px;
      display: grid;
      gap: 16px;
    }}
    .top-grid {{
      display: grid;
      grid-template-columns: 1fr 1.35fr;
      gap: 16px;
      align-items: start;
    }}
    @media (max-width: 920px) {{
      .top-grid {{ grid-template-columns: 1fr; }}
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 4px;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
    }}
    .card-header {{
      background: #f8fafc;
      border-bottom: 1px solid var(--border);
      padding: 10px 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .card-header h2 {{
      margin: 0;
      font-size: 14px;
      color: var(--navy);
      text-transform: uppercase;
      letter-spacing: 0.4px;
    }}
    .card-body {{
      padding: 14px;
    }}
    .form-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 10px 12px;
    }}
    .field {{
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .field-full {{
      grid-column: 1 / -1;
    }}
    label {{
      font-size: 12px;
      font-weight: 600;
      color: var(--slate);
    }}
    input[type="text"], select {{
      width: 100%;
      padding: 7px 9px;
      border: 1px solid #94a3b8;
      border-radius: 3px;
      font-size: 13px;
      background: #ffffff;
      color: #0f172a;
    }}
    input[type="text"]:focus, select:focus {{
      outline: 2px solid #2563eb;
      border-color: #2563eb;
    }}
    .actions {{
      margin-top: 12px;
      display: flex;
      gap: 8px;
      align-items: center;
    }}
    button, .btn-link {{
      padding: 8px 14px;
      font-size: 13px;
      font-weight: 600;
      border-radius: 3px;
      cursor: pointer;
      text-decoration: none;
      display: inline-block;
    }}
    .btn-primary {{
      background: var(--navy);
      color: #ffffff;
      border: 1px solid var(--navy-dark);
    }}
    .btn-primary:hover {{ background: var(--navy-dark); }}
    .btn-secondary {{
      background: #f1f5f9;
      color: var(--slate);
      border: 1px solid #cbd5e1;
    }}
    .status-box {{
      margin-top: 12px;
      padding: 10px 12px;
      border-radius: 4px;
      border: 1px solid var(--border);
      background: #f8fafc;
    }}
    .panel-success {{
      background: var(--ok-bg);
      border-color: var(--ok-border);
      color: var(--ok-text);
    }}
    .panel-warning {{
      background: var(--warn-bg);
      border-color: var(--warn-border);
      color: var(--warn-text);
    }}
    .panel-error {{
      background: var(--err-bg);
      border-color: var(--err-border);
      color: var(--err-text);
    }}
    .panel-idle {{
      background: #f8fafc;
      border-color: #cbd5e1;
      color: var(--slate);
    }}
    .kv-grid {{
      display: grid;
      grid-template-columns: 155px 1fr;
      gap: 4px 8px;
      margin-top: 8px;
      font-size: 13px;
    }}
    .kv-label {{
      font-weight: 600;
      color: var(--slate);
    }}
    .mono {{ font-family: Consolas, "Courier New", monospace; }}
    .strong {{ font-weight: 700; }}
    .small {{ font-size: 12px; }}
    .tiny {{ font-size: 11px; color: var(--muted); }}
    .right {{ text-align: right; }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 3px;
      font-family: Consolas, monospace;
      font-size: 12px;
      font-weight: 700;
    }}
    .badge-ok {{ background: #d1fae5; color: #065f46; border: 1px solid #10b981; }}
    .badge-warn {{ background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; }}
    .badge-neutral {{ background: #e2e8f0; color: #334155; border: 1px solid #94a3b8; }}
    .proc-tag {{
      display: inline-block;
      padding: 2px 6px;
      border-radius: 3px;
      font-weight: 700;
      font-size: 12px;
      font-family: Consolas, monospace;
    }}
    .proc-df-01 {{ background: #dbeafe; color: #1e40af; }}
    .proc-df-02 {{ background: #ede9fe; color: #5b21b6; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th, td {{
      padding: 8px 10px;
      border-bottom: 1px solid #e2e8f0;
      text-align: left;
    }}
    th {{
      background: #f1f5f9;
      color: var(--navy);
      font-size: 12px;
      text-transform: uppercase;
    }}
    .empty-row {{
      text-align: center;
      color: var(--muted);
      padding: 18px;
    }}
    .error-list {{
      margin: 6px 0 0 18px;
      padding: 0;
    }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 12px;
      padding: 12px 16px 24px;
    }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>SIGA-Doc · Portal Administrativo Legacy</h1>
      <div class="subtitle">Registro Institucional Independiente de Expedientes Aprobados (DF-01 / DF-02)</div>
    </div>
    <div class="env-pill">PUERTO 8081 · BD INDEPENDIENTE · SIN API PÚBLICA</div>
  </header>

  <main>
    <div class="top-grid">
      <!-- PANEL 1: CONSULTA / CONCILIACION -->
      <section class="card" aria-labelledby="heading-search">
        <div class="card-header">
          <h2 id="heading-search">1. Consulta de Expediente Existente</h2>
          <span class="small mono">Unicidad / Conciliación</span>
        </div>
        <div class="card-body">
          <form id="search-form" method="GET" action="/">
            <div class="field">
              <label for="search-expedient-code">Código de expediente a consultar</label>
              <input
                type="text"
                id="search-expedient-code"
                name="q"
                data-testid="search-expedient-code"
                value="{_e(search_query)}"
                placeholder="Ej. EXP-2026-000001"
                autocomplete="off"
              />
            </div>
            <div class="actions">
              <button type="submit" id="btn-search" data-testid="btn-search" class="btn-primary">Consultar registro</button>
              <a href="/" id="btn-clear-search" class="btn-link btn-secondary">Limpiar</a>
            </div>
          </form>

          <div id="search-result-panel" data-testid="search-result-panel" class="status-box">
            <div>
              Estado de consulta:
              <output id="search-status" data-testid="search-status" class="badge {search_badge_cls}">{_e(search_status)}</output>
            </div>
            <p id="search-message" style="margin: 8px 0 4px;">{_e(search_msg)}</p>
            <div class="kv-grid">
              <span class="kv-label">Código expediente:</span>
              <span id="search-result-expedient-code" data-testid="search-result-expedient-code" class="mono strong">{_e(search_exp)}</span>
              <span class="kv-label">Código externo:</span>
              <span id="search-result-external-code" data-testid="search-result-external-code" class="mono strong">{_e(search_ext)}</span>
              <span class="kv-label">Trámite:</span>
              <span id="search-result-procedure-code" class="mono">{_e(search_proc)}</span>
              <span class="kv-label">Monto aprobado:</span>
              <span id="search-result-amount" class="mono">{_e(search_amt)}</span>
              <span class="kv-label">Confirmado UTC:</span>
              <span id="search-result-confirmed-at" data-testid="search-result-confirmed-at" class="mono">{_e(search_conf)}</span>
            </div>
          </div>
        </div>
      </section>

      <!-- PANEL 2: REGISTRO DE EXPEDIENTE -->
      <section class="card" aria-labelledby="heading-register">
        <div class="card-header">
          <h2 id="heading-register">2. Registro de Expediente Aprobado</h2>
          <span class="small mono">Payload RPA v1.0.0</span>
        </div>
        <div class="card-body">
          <form id="register-form" method="POST" action="/register">
            <div class="form-grid">
              <div class="field">
                <label for="reg-expedient-code">Código de expediente *</label>
                <input
                  type="text"
                  id="reg-expedient-code"
                  name="expedient_code"
                  data-testid="reg-expedient-code"
                  value="{_e(fv.get('expedient_code', ''))}"
                  placeholder="EXP-2026-000001"
                  required="required"
                  autocomplete="off"
                />
              </div>
              <div class="field">
                <label for="reg-procedure-code">Tipo de trámite *</label>
                <select id="reg-procedure-code" name="procedure_code" data-testid="reg-procedure-code" required="required">
                  <option value="DF-01"{opt_df01}>{_e(PROCEDURE_LABELS['DF-01'])}</option>
                  <option value="DF-02"{opt_df02}>{_e(PROCEDURE_LABELS['DF-02'])}</option>
                </select>
              </div>
              <div class="field">
                <label for="reg-amount">Monto aprobado (ej. 350.00)</label>
                <input
                  type="text"
                  id="reg-amount"
                  name="approved_amount"
                  data-testid="reg-amount"
                  value="{_e(fv.get('approved_amount', ''))}"
                  placeholder="350.00"
                  autocomplete="off"
                />
              </div>
              <div class="field">
                <label for="reg-currency">Moneda *</label>
                <select id="reg-currency" name="currency" data-testid="reg-currency" required="required">
                  <option value="PEN" selected="selected">PEN — Sol peruano</option>
                </select>
              </div>
              <div class="field">
                <label for="reg-approved-at">Fecha aprobación UTC (approvedAt) *</label>
                <input
                  type="text"
                  id="reg-approved-at"
                  name="approved_at"
                  data-testid="reg-approved-at"
                  value="{_e(fv.get('approved_at', ''))}"
                  placeholder="2026-12-11T06:00:00Z"
                  required="required"
                  autocomplete="off"
                />
              </div>
              <div class="field">
                <label for="reg-review-id">ID de evaluación (reviewId) *</label>
                <input
                  type="text"
                  id="reg-review-id"
                  name="review_id"
                  data-testid="reg-review-id"
                  value="{_e(fv.get('review_id', ''))}"
                  placeholder="UUID de evaluación"
                  required="required"
                  autocomplete="off"
                />
              </div>
              <div class="field">
                <label for="reg-revision-id">ID de revisión (revisionId) *</label>
                <input
                  type="text"
                  id="reg-revision-id"
                  name="revision_id"
                  data-testid="reg-revision-id"
                  value="{_e(fv.get('revision_id', ''))}"
                  placeholder="UUID de revisión"
                  required="required"
                  autocomplete="off"
                />
              </div>
              <div class="field">
                <label for="reg-job-id">ID de tarea RPA (jobId) *</label>
                <input
                  type="text"
                  id="reg-job-id"
                  name="job_id"
                  data-testid="reg-job-id"
                  value="{_e(fv.get('job_id', ''))}"
                  placeholder="UUID de tarea RPA"
                  required="required"
                  autocomplete="off"
                />
              </div>
            </div>

            <div class="actions">
              <button type="submit" id="btn-register" data-testid="btn-register" class="btn-primary">Registrar Expediente</button>
            </div>
          </form>

          <div id="confirm-panel" data-testid="confirm-panel" class="status-box {confirm_cls}">
            <div>
              Resultado de registro:
              <output id="confirm-status" data-testid="confirm-status" class="badge badge-neutral">{_e(confirm_status)}</output>
            </div>
            <p id="confirm-message" style="margin: 8px 0 4px;">{_e(confirm_msg)}</p>
            {confirm_errors_html}
            <div class="kv-grid">
              <span class="kv-label">Expediente confirmado:</span>
              <span id="confirm-expedient-code" data-testid="confirm-expedient-code" class="mono strong">{_e(confirm_exp)}</span>
              <span class="kv-label">Código externo:</span>
              <span id="confirm-external-code" data-testid="confirm-external-code" class="mono strong">{_e(confirm_ext)}</span>
              <span class="kv-label">Confirmado UTC:</span>
              <span id="confirm-confirmed-at" data-testid="confirm-confirmed-at" class="mono">{_e(confirm_at)}</span>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- PANEL 3: LISTADO DE REGISTROS -->
    <section class="card" aria-labelledby="heading-list">
      <div class="card-header">
        <h2 id="heading-list">3. Expedientes Registrados en SIGA-Doc</h2>
        <span class="small mono">Total registrados: <strong id="records-count">{total_count}</strong></span>
      </div>
      <div class="card-body" style="padding: 0; overflow-x: auto;">
        <table id="records-table" data-testid="records-table">
          <thead>
            <tr>
              <th>Código externo</th>
              <th>Código expediente</th>
              <th>Trámite</th>
              <th class="right">Monto aprobado</th>
              <th>Aprobado UTC</th>
              <th>Confirmado UTC</th>
              <th>Job ID</th>
            </tr>
          </thead>
          <tbody>
            {rows_html}
          </tbody>
        </table>
      </div>
    </section>
  </main>

  <footer>
    SIGA-Doc Portal Legacy Simulado (IMP-021) · Almacenamiento independiente SQLite · Sin acceso a DocuFlow AI DB
  </footer>
</body>
</html>
"""
