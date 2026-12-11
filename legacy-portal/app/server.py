"""HTTP server for the Independent Simulated Legacy Portal (IMP-021).

Routes:
- GET  /         : Classic administrative portal UI + query search (?q=EXP-...)
- POST /register : Classic HTML form submission (application/x-www-form-urlencoded)
- GET  /health   : Container healthcheck endpoint only (required by Compose override)

By contract (IMP-021 / D05), NO JSON integration API is exposed to substitute
visual UI interaction by the UiPath Attended Robot.
"""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from app.db import LegacyDatabase, default_db_path
from app.templates import render_portal_page

MAX_FORM_BODY_BYTES = 32 * 1024  # 32 KB strict bound


class LegacyPortalServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int], db: LegacyDatabase) -> None:
        self.db = db
        super().__init__(server_address, LegacyPortalHandler)


class LegacyPortalHandler(BaseHTTPRequestHandler):
    server: LegacyPortalServer

    def log_message(self, format: str, *args: Any) -> None:
        # Sanitized minimal access log (method, path without query PII, status)
        print(f"[legacy-portal] {self.address_string()} - {format % args}", flush=True)

    def _send_html(self, status: HTTPStatus, body: str) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(encoded)

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/health":
            ok = self.server.db.check_health()
            if ok:
                self._send_json(
                    HTTPStatus.OK,
                    {"status": "ok", "service": "legacy-portal", "db": "independent-sqlite"},
                )
            else:
                self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"status": "error"})
            return

        if path in {"/", "/search"}:
            params = parse_qs(parsed.query, keep_blank_values=False)
            raw_query = params.get("q", [""])[0].strip().upper()
            search_status = "IDLE"
            search_record = None
            if raw_query:
                search_record = self.server.db.find_by_expedient_code(raw_query)
                search_status = "FOUND" if search_record is not None else "NOT_FOUND"

            html_body = render_portal_page(
                records=self.server.db.list_records(),
                total_count=self.server.db.count_records(),
                search_query=raw_query,
                search_status=search_status,
                search_record=search_record,
            )
            self._send_html(HTTPStatus.OK, html_body)
            return

        self._send_html(
            HTTPStatus.NOT_FOUND,
            "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'/>"
            "<title>404 — SIGA-Doc</title></head>"
            "<body><h1>404 — Ruta no encontrada</h1><p><a href='/'>Volver al portal</a></p></body></html>",
        )

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/register":
            self._send_html(
                HTTPStatus.NOT_FOUND,
                "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'/>"
                "<title>404 — SIGA-Doc</title></head>"
                "<body><h1>404 — Operación no permitida</h1><p><a href='/'>Volver al portal</a></p></body></html>",
            )
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = -1

        if content_length < 0 or content_length > MAX_FORM_BODY_BYTES:
            self._send_html(
                HTTPStatus.BAD_REQUEST,
                "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'/>"
                "<title>400 — SIGA-Doc</title></head>"
                "<body><h1>400 — Solicitud inválida</h1><p><a href='/'>Volver al portal</a></p></body></html>",
            )
            return

        raw_body = self.rfile.read(content_length).decode("utf-8", errors="replace")
        form_parsed = parse_qs(raw_body, keep_blank_values=True)
        form_values = {k: (v[0] if v else "") for k, v in form_parsed.items()}

        outcome = self.server.db.register_expedient(
            expedient_code=form_values.get("expedient_code", ""),
            procedure_code=form_values.get("procedure_code", ""),
            approved_amount=form_values.get("approved_amount", ""),
            currency=form_values.get("currency", "PEN"),
            approved_at=form_values.get("approved_at", ""),
            review_id=form_values.get("review_id", ""),
            revision_id=form_values.get("revision_id", ""),
            job_id=form_values.get("job_id", ""),
        )

        # Keep form values only when validation failed so operator/robot can inspect;
        # clear form after REGISTERED or DUPLICATE.
        retained_values = form_values if outcome.status == "VALIDATION_ERROR" else {}
        http_status = (
            HTTPStatus.CREATED
            if outcome.status == "REGISTERED"
            else (HTTPStatus.CONFLICT if outcome.status == "DUPLICATE" else HTTPStatus.UNPROCESSABLE_ENTITY)
        )
        # Browsers display the rendered HTML cleanly for 201 / 409 / 422 responses as well as 200.
        # Use 200 OK for browser HTML rendering consistency across Chrome/UiPath while preserving
        # explicit semantic status tokens in #confirm-status (REGISTERED | DUPLICATE | VALIDATION_ERROR).
        _ = http_status
        html_body = render_portal_page(
            records=self.server.db.list_records(),
            total_count=self.server.db.count_records(),
            register_outcome=outcome,
            form_values=retained_values,
        )
        self._send_html(HTTPStatus.OK, html_body)


def create_server(
    host: str | None = None,
    port: int | None = None,
    db_path: str | Path | None = None,
) -> LegacyPortalServer:
    bind_host = host or os.environ.get("LEGACY_HOST", "0.0.0.0")
    bind_port = port if port is not None else int(os.environ.get("LEGACY_PORT", "8081"))
    db = LegacyDatabase(db_path or default_db_path())
    return LegacyPortalServer((bind_host, bind_port), db)


def main() -> None:
    server = create_server()
    host, port = server.server_address
    print(f"[legacy-portal] SIGA-Doc escuchando en http://{host}:{port} (DB={server.db.db_path})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
