#!/usr/bin/env python3
"""Verifica la integridad de los 18 artefactos congelados en docs/contracts/manifest-v1.0.0.json."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "docs" / "contracts" / "manifest-v1.0.0.json"


def main() -> int:
    if not MANIFEST_PATH.exists():
        print(f"ERROR: No existe {MANIFEST_PATH}", file=sys.stderr)
        return 1

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    version = manifest.get("contractVersion")
    expected_count = manifest.get("artifactCount")
    artifacts = manifest.get("artifacts", [])

    if version != "1.0.0":
        print(f"ERROR: contractVersion inesperada: {version!r}", file=sys.stderr)
        return 1
    if expected_count != 18 or len(artifacts) != 18:
        print(
            f"ERROR: se esperaban 18 artefactos, manifest={expected_count}, lista={len(artifacts)}",
            file=sys.stderr,
        )
        return 1

    seen: set[str] = set()
    errors: list[str] = []
    for entry in artifacts:
        rel_path = entry["path"]
        if rel_path in seen:
            errors.append(f"Ruta duplicada en manifiesto: {rel_path}")
            continue
        seen.add(rel_path)

        if rel_path == "docs/contracts/manifest-v1.0.0.json":
            errors.append("El manifiesto no debe incluirse en su propio conjunto de hashes.")
            continue

        full_path = ROOT / rel_path
        if not full_path.exists():
            errors.append(f"Falta artefacto congelado: {rel_path}")
            continue

        raw = full_path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if len(raw) != entry["sizeBytes"]:
            errors.append(
                f"Tamano distinto en {rel_path}: esperado {entry['sizeBytes']}, observado {len(raw)}"
            )
        if digest != entry["sha256"]:
            errors.append(
                f"SHA-256 distinto en {rel_path}: esperado {entry['sha256']}, observado {digest}"
            )

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(
        f"OK: manifest v{version} — {len(artifacts)}/{expected_count} artefactos congelados verificados por SHA-256."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
