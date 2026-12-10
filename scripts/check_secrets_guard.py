#!/usr/bin/env python3
"""Comprobacion local de proteccion de secretos y archivos prohibidos en Git (sin imprimir valores sensibles)."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PATH_PATTERNS = [
    re.compile(r"(^|/)\.env(\.[^/]+)?$"),
    re.compile(r"\.(pem|key|p12|pfx|sqlite|sqlite3|db|nupkg)$", re.IGNORECASE),
    re.compile(r"(^|/)codex-session-.*\.md$"),
    re.compile(r"(^|/)(__pycache__|\.venv|node_modules)/"),
]

ALLOWED_PATHS = {
    ".env.example",
}

SECRET_CONTENT_PATTERNS = [
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("resend_api_key", re.compile(r"(?<![0-9A-Za-z_])re_[0-9A-Za-z_]{20,}")),
    ("github_pat", re.compile(r"(ghp|gho|ghu|ghs|ghr)_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{20,}")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]

BINARY_EXTENSIONS = {".docx", ".png", ".jpg", ".jpeg", ".pdf", ".ico", ".woff", ".woff2"}


def git_paths(args: list[str]) -> list[str]:
    res = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--tracked"
    if mode == "--staged":
        files = git_paths(["diff", "--cached", "--name-only", "--diff-filter=ACMR"])
    else:
        files = git_paths(["ls-files"])

    # Verificar que .env este ignorado por Git
    env_ignored = subprocess.run(
        ["git", "check-ignore", "--quiet", ".env"],
        cwd=ROOT,
    ).returncode == 0
    if not env_ignored:
        print("ERROR: .env NO esta protegido por .gitignore", file=sys.stderr)
        return 1

    findings: list[str] = []
    for rel in files:
        norm = rel.replace("\\", "/")
        if norm not in ALLOWED_PATHS:
            for pat in FORBIDDEN_PATH_PATTERNS:
                if pat.search(norm):
                    findings.append(f"Ruta prohibida en Git ({mode}): {norm}")
                    break

        full = ROOT / norm
        if not full.exists() or full.suffix.lower() in BINARY_EXTENSIONS:
            continue
        try:
            text = full.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for label, pat in SECRET_CONTENT_PATTERNS:
            if pat.search(text):
                findings.append(f"Posible secreto detectado [{label}] en {norm} (valor omitido)")

        if norm == ".env.example":
            secret_keys = {
                "GEMINI_API_KEY",
                "RESEND_API_KEY",
                "JWT_SECRET_KEY",
                "UIPATH_API_TOKEN",
                "N8N_API_TOKEN",
                "N8N_WEBHOOK_TOKEN",
                "N8N_ENCRYPTION_KEY",
                "GF_SECURITY_ADMIN_PASSWORD",
                "GHCR_TOKEN",
            }
            for line in text.splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip() in secret_keys and v.strip():
                    findings.append(f"Secreto no vacio en .env.example para clave {k.strip()}")

    if findings:
        for item in findings:
            print(f"ERROR: {item}", file=sys.stderr)
        return 1

    print(f"OK: guard de secretos ({mode}) superado sobre {len(files)} archivos; .env ignorado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
