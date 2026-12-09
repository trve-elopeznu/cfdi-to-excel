"""Nombres de mes para los Excel y sus hojas."""
from __future__ import annotations

from datetime import date
from typing import Dict

MESES = ("ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC")


def nombre_mes(fecha: date) -> str:
    return MESES[fecha.month - 1]


def marcadores(fecha: date) -> Dict[str, str]:
    """Valores para el nombre del Excel: {anio} {mes} {mes_nombre}."""
    return {"anio": str(fecha.year), "mes": f"{fecha.month:02d}", "mes_nombre": nombre_mes(fecha)}
