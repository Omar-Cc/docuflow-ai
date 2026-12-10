"""Immutable RFC 6901 JSON Pointer read/apply helpers for extraction corrections (RN-010)."""

from __future__ import annotations

import copy
from typing import Any

from app.modules.ai.contracts import decode_json_pointer


def get_pointer_value(data: dict[str, Any], pointer: str) -> Any:
    """Return current value at RFC 6901 `pointer` inside `data` or raise KeyError/IndexError."""
    tokens = decode_json_pointer(pointer)
    current: Any = data
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                raise KeyError(f"Puntero inexistente: {pointer}")
            current = current[token]
        elif isinstance(current, list):
            if not token.isdigit() or (len(token) > 1 and token.startswith("0")):
                raise KeyError(f"Índice de lista inválido en puntero: {pointer}")
            idx = int(token)
            if idx < 0 or idx >= len(current):
                raise IndexError(f"Índice fuera de rango en puntero: {pointer}")
            current = current[idx]
        else:
            raise KeyError(f"No navegable en puntero: {pointer}")
    return current


def set_pointer_value_immutable(
    data: dict[str, Any],
    pointer: str,
    new_value: Any,
) -> tuple[dict[str, Any], Any]:
    """Return `(updated_copy, previous_value)` without mutating `data` in place."""
    tokens = decode_json_pointer(pointer)
    cloned = copy.deepcopy(data)
    current: Any = cloned
    for token in tokens[:-1]:
        if isinstance(current, dict):
            if token not in current:
                raise KeyError(f"Puntero inexistente: {pointer}")
            current = current[token]
        elif isinstance(current, list):
            if not token.isdigit() or (len(token) > 1 and token.startswith("0")):
                raise KeyError(f"Índice de lista inválido: {pointer}")
            idx = int(token)
            if idx < 0 or idx >= len(current):
                raise IndexError(f"Índice fuera de rango: {pointer}")
            current = current[idx]
        else:
            raise KeyError(f"No navegable en puntero: {pointer}")

    last = tokens[-1]
    if isinstance(current, dict):
        if last not in current:
            raise KeyError(f"Campo inexistente en puntero: {pointer}")
        previous = current[last]
        current[last] = new_value
        return cloned, previous
    if isinstance(current, list):
        if not last.isdigit() or (len(last) > 1 and last.startswith("0")):
            raise KeyError(f"Índice de lista inválido: {pointer}")
        idx = int(last)
        if idx < 0 or idx >= len(current):
            raise IndexError(f"Índice fuera de rango: {pointer}")
        previous = current[idx]
        current[idx] = new_value
        return cloned, previous
    raise KeyError(f"No se puede asignar valor en puntero: {pointer}")
