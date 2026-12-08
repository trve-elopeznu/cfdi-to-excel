"""Utilidades de periodos (bimestres)."""
from __future__ import annotations

from datetime import date

BIMESTRES = ("ENE-FEB", "MAR-ABR", "MAY-JUN", "JUL-AGO", "SEP-OCT", "NOV-DIC")


def nombre_bimestre(fecha: date) -> str:
    """Devuelve el nombre del bimestre, p. ej. 'NOV-DIC' para noviembre o diciembre."""
    return BIMESTRES[(fecha.month - 1) // 2]
