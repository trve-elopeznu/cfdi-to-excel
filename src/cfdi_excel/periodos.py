"""Utilidades de periodos (meses y bimestres)."""
from __future__ import annotations

from datetime import date
from typing import Dict

MESES = ("ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC")
MESES_COMPLETOS = ("ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO",
                   "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE")
BIMESTRES = ("ENE-FEB", "MAR-ABR", "MAY-JUN", "JUL-AGO", "SEP-OCT", "NOV-DIC")
ORDEN_HOJAS = MESES + BIMESTRES


def nombre_mes(fecha: date) -> str:
    return MESES[fecha.month - 1]


def nombre_bimestre(fecha: date) -> str:
    """Devuelve el nombre del bimestre, p. ej. 'NOV-DIC' para noviembre o diciembre."""
    return BIMESTRES[(fecha.month - 1) // 2]


def marcadores(fecha: date) -> Dict[str, str]:
    """Valores disponibles para el nombre del Excel: {anio} {mes} {mes_nombre} {mes_completo} {bimestre}."""
    return {
        "anio": str(fecha.year),
        "mes": f"{fecha.month:02d}",
        "mes_nombre": nombre_mes(fecha),
        "mes_completo": MESES_COMPLETOS[fecha.month - 1],
        "bimestre": nombre_bimestre(fecha),
    }
