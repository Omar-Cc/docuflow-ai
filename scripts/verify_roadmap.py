"""Verify the preserved baseline and exact byte reconstruction; no writes."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "docs/roadmap/manifest.json").read_text(encoding="utf-8"))
def digest(data):
    return hashlib.sha256(data).hexdigest()
def require(condition, message):
    if not condition:
        raise ValueError(message)
try:
    master = (ROOT / manifest["canonical_roadmap"]).read_bytes()
    require(digest(master) == manifest["sha256"], "Roadmap original alterado")
    require(len(master) == manifest["bytes"], "Tamaño original diferente")
    require(len(master.splitlines()) == manifest["lines"], "Líneas originales diferentes")
    spec = manifest["specification"]
    original = (ROOT / spec["path"]).read_bytes()
    require(digest(original) == spec["sha256"] and len(original) == spec["bytes"], "Especificación Word alterada")
    parts = manifest["parts"]
    require(len(parts) == 58, "Número de fragmentos diferente")
    require(sum("/units/" in part["path"] for part in parts) == 35, "Número de fichas diferente")
    chunks = []
    next_line = 1
    for part in parts:
        data = (ROOT / part["path"]).read_bytes()
        require(digest(data) == part["sha256"] and len(data) == part["bytes"], "Fragmento alterado: " + part["path"])
        require(part["line_start"] == next_line, "Rango discontinuo: " + part["path"])
        require(len(data.splitlines()) == part["line_end"] - part["line_start"] + 1, "Rango incorrecto: " + part["path"])
        next_line = part["line_end"] + 1
        chunks.append(data)
    require(next_line == manifest["lines"] + 1, "Rango incompleto")
    require(b"".join(chunks) == master, "Reconstrucción no idéntica al original")
except (OSError, ValueError, KeyError) as exc:
    print(f"ERROR: {exc}", file=sys.stderr)
    sys.exit(1)
print(f"OK: {len(parts)} fragmentos; 35 fichas; reconstrucción byte a byte idéntica; Word íntegro.")
print(f"SHA-256 roadmap: {manifest['sha256']}")
