"""Herramienta para registrar facturas CFDI (XML) en un Excel."""
from __future__ import annotations

from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]


def leer_version() -> str:
    try:
        return (RAIZ_PROYECTO / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "desconocida"


__version__ = leer_version()
