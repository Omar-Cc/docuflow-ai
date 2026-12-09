#!/usr/bin/env python3
"""Sanitized HTTP integration smoke verifier for DocuFlow AI (IMP-007).

Uses Python standard library only so it runs identically on DEV (Windows),
INT/E2E (Windows), and GitHub Actions (Linux) without extra dependencies.
Never prints secrets or executes external provider calls (Gemini/Resend/UiPath).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from typing import Any


def _request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    timeout: float = 10.0,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_headers = {k.lower(): v for k, v in resp.headers.items()}
            return int(resp.status), raw_headers, resp.read()
    except urllib.error.HTTPError as exc:
        raw_headers = {k.lower(): v for k, v in exc.headers.items()}
        return int(exc.code), raw_headers, exc.read()


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def verify_backend(backend_url: str, allowed_origin: str) -> None:
    base = backend_url.rstrip("/")

    # 1. GET /health
    corr_id = "00000000-0000-4000-8000-000000000707"
    status, headers, body = _request(
        f"{base}/health",
        headers={"X-Correlation-Id": corr_id, "Origin": allowed_origin},
    )
    _assert(status == 200, f"GET /health expected 200, got {status}")
    payload: Any = json.loads(body.decode("utf-8"))
    _assert(payload == {"status": "ok"}, f"Unexpected /health payload: {payload!r}")
    _assert(
        headers.get("x-correlation-id") == corr_id,
        f"Expected echoed X-Correlation-Id={corr_id}, got {headers.get('x-correlation-id')!r}",
    )
    _assert(
        headers.get("access-control-allow-origin") == allowed_origin,
        f"Expected CORS allow-origin={allowed_origin}, got {headers.get('access-control-allow-origin')!r}",
    )
    print(f"[PASS] Backend GET /health -> 200 ok + X-Correlation-Id + CORS ({allowed_origin})")

    # 2. CORS preflight OPTIONS for allowed origin
    status, headers, _ = _request(
        f"{base}/health",
        method="OPTIONS",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization,Content-Type,If-Match,Idempotency-Key,X-Correlation-Id",
        },
    )
    _assert(status == 200, f"CORS preflight expected 200, got {status}")
    _assert(
        headers.get("access-control-allow-origin") == allowed_origin,
        f"Preflight missing allow-origin={allowed_origin}: {headers!r}",
    )
    print(f"[PASS] Backend CORS preflight OPTIONS ({allowed_origin}) -> 200")

    # 3. Disallowed origin must NOT receive Access-Control-Allow-Origin
    disallowed = "http://unauthorized.example"
    status, headers, _ = _request(f"{base}/health", headers={"Origin": disallowed})
    _assert(status == 200, f"GET /health with disallowed origin expected 200, got {status}")
    _assert(
        "access-control-allow-origin" not in headers,
        f"Unexpected CORS header for disallowed origin: {headers.get('access-control-allow-origin')!r}",
    )
    print("[PASS] Backend CORS rejects unauthorized origin")

    # 4. Contractual 404 sanitized Error payload
    status, _, body = _request(
        f"{base}/api/v1/nonexistent",
        headers={"X-Correlation-Id": "00000000-0000-4000-8000-000000000404"},
    )
    _assert(status == 404, f"Expected 404 on unknown route, got {status}")
    err_404 = json.loads(body.decode("utf-8"))
    _assert(err_404.get("code") == "NOT_FOUND", f"Unexpected 404 error code: {err_404!r}")
    _assert(
        err_404.get("correlationId") == "00000000-0000-4000-8000-000000000404",
        f"Missing/mismatched correlationId in 404: {err_404!r}",
    )
    print("[PASS] Backend contractual 404 NOT_FOUND sanitized response")

    # 5. Contractual 405 sanitized Error payload
    status, _, body = _request(
        f"{base}/health",
        method="POST",
        headers={"X-Correlation-Id": "00000000-0000-4000-8000-000000000405"},
    )
    _assert(status == 405, f"Expected 405 on POST /health, got {status}")
    err_405 = json.loads(body.decode("utf-8"))
    _assert(err_405.get("code") == "BAD_REQUEST", f"Unexpected 405 error code: {err_405!r}")
    print("[PASS] Backend contractual 405 BAD_REQUEST sanitized response")


def verify_frontend(
    frontend_url: str,
    expected_api_base: str,
    *,
    expect_nginx: bool,
) -> None:
    base = frontend_url.rstrip("/")

    # 1. Nginx healthcheck (when running production container)
    if expect_nginx:
        status, _, body = _request(f"{base}/nginx-health")
        _assert(status == 200, f"GET /nginx-health expected 200, got {status}")
        _assert(body.decode("utf-8").strip() == "ok", f"Unexpected /nginx-health body: {body!r}")
        print("[PASS] Frontend GET /nginx-health -> 200 ok")

    # 2. Root index.html
    status, headers, body = _request(f"{base}/")
    _assert(status == 200, f"GET / expected 200, got {status}")
    html = body.decode("utf-8")
    _assert('<div id="root"></div>' in html, "Frontend index.html missing #root mount point")
    _assert("DocuFlow AI" in html, "Frontend index.html missing DocuFlow AI title")
    if expect_nginx:
        _assert(
            '<script src="/config.js"></script>' in html,
            "Frontend index.html missing runtime /config.js script injection",
        )
    print("[PASS] Frontend GET / -> 200 HTML shell rendered")

    # 3. Runtime /config.js (when running production Nginx container)
    if expect_nginx:
        status, headers, body = _request(f"{base}/config.js")
        _assert(status == 200, f"GET /config.js expected 200, got {status}")
        cfg_text = body.decode("utf-8")
        _assert(
            "window.__DOCUFLOW_CONFIG__" in cfg_text,
            "Runtime /config.js missing window.__DOCUFLOW_CONFIG__",
        )
        _assert(
            expected_api_base.rstrip("/") in cfg_text,
            f"Runtime /config.js missing expected API_PUBLIC_BASE_URL={expected_api_base!r}",
        )
        _assert(
            "RESEND_API_KEY" not in cfg_text and "GEMINI_API_KEY" not in cfg_text,
            "Sensitive key name found in /config.js",
        )
        print(f"[PASS] Frontend GET /config.js -> 200 public config ({expected_api_base})")

    # 4. SPA client-side routing fallback
    for route in ("/expedients", "/design-system", "/expedients/EXP-SINT-0002"):
        status, _, body = _request(f"{base}{route}")
        _assert(status == 200, f"SPA route {route} expected 200, got {status}")
        _assert(
            '<div id="root"></div>' in body.decode("utf-8"),
            f"SPA route {route} did not fall back to index.html",
        )
    print("[PASS] Frontend SPA fallback routes (/expedients, /design-system, /expedients/EXP-SINT-0002) -> 200")

    # 5. Local PDF worker (.mjs) served with JavaScript MIME type
    match = re.search(r'src="(/assets/index-[^"]+\.js)"', html)
    _assert(match is not None, "Could not locate main JS bundle reference in index.html")
    main_js_path = match.group(1)
    status, _, js_body = _request(f"{base}{main_js_path}")
    _assert(status == 200, f"Main bundle {main_js_path} expected 200, got {status}")
    js_text = js_body.decode("utf-8", errors="ignore")
    worker_match = re.search(r"pdf\.worker\.min-[A-Za-z0-9_-]+\.mjs", js_text)
    if worker_match is None:
        # Check vendor-pdf chunk referenced from index.html or main bundle
        pdf_chunk_match = re.search(r"/assets/vendor-pdf-[A-Za-z0-9_-]+\.js", html + js_text)
        _assert(pdf_chunk_match is not None, "Could not locate vendor-pdf chunk or pdf.worker reference")
        status, _, pdf_js_body = _request(f"{base}{pdf_chunk_match.group(0)}")
        _assert(status == 200, f"vendor-pdf chunk expected 200, got {status}")
        worker_match = re.search(
            r"pdf\.worker\.min-[A-Za-z0-9_-]+\.mjs",
            pdf_js_body.decode("utf-8", errors="ignore"),
        )
    _assert(worker_match is not None, "Could not find local pdf.worker.min-*.mjs reference in built JS")
    worker_url = f"{base}/assets/{worker_match.group(0)}"
    status, headers, worker_body = _request(worker_url)
    _assert(status == 200, f"Local PDF worker {worker_url} expected 200, got {status}")
    content_type = headers.get("content-type", "")
    _assert(
        "javascript" in content_type.lower(),
        f"Local PDF worker must be served as JavaScript MIME type, got {content_type!r}",
    )
    _assert(len(worker_body) > 100_000, f"PDF worker unexpectedly small: {len(worker_body)} bytes")
    print(f"[PASS] Frontend local PDF worker ({worker_match.group(0)}) -> 200 {content_type}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify DocuFlow AI integrated HTTP smoke checks.")
    parser.add_argument("--backend-url", default="http://127.0.0.1:8000")
    parser.add_argument("--frontend-url", default="http://127.0.0.1:3000")
    parser.add_argument("--allowed-origin", default="http://127.0.0.1:3000")
    parser.add_argument(
        "--expect-nginx",
        action="store_true",
        help="Require Nginx-specific /nginx-health and /config.js endpoints.",
    )
    args = parser.parse_args()

    verify_backend(args.backend_url, args.allowed_origin)
    verify_frontend(args.frontend_url, args.backend_url, expect_nginx=args.expect_nginx)
    print("OK: All DocuFlow AI HTTP integration smoke checks passed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
