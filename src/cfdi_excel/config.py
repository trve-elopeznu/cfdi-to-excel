"""Lectura y validación de config.ini."""
from __future__ import annotations

import configparser
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional

from .periodos import nombre_bimestre

RFC_RE = re.compile(r"^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}$")
CARACTERES_PROHIBIDOS_HOJA = set('[]:*?/\\')
COMILLAS = "\"'“”‘’«»"


class ConfigError(Exception):
    """Error de configuración con mensaje en español para el usuario."""


@dataclass
class Config:
    ruta_config: Path
    carpeta_facturas: Path
    archivo_excel: str
    rfc_propio: str
    hoja: Optional[str]
    etiqueta_moneda: str
    formato_fecha: str
    carpeta_backups: Path
    carpeta_logs: Path
    abrir_excel: bool

    def ruta_excel(self, fecha: date) -> Path:
        nombre = self.archivo_excel.format(anio=fecha.year, bimestre=nombre_bimestre(fecha))
        return _ruta(nombre, self.ruta_config.parent)

    def nombre_hoja(self, fecha: date) -> str:
        return self.hoja or nombre_bimestre(fecha)


def _limpiar(valor: str) -> str:
    return valor.strip().strip(COMILLAS).strip()


def _ruta(valor: str, base: Path) -> Path:
    p = Path(_limpiar(valor)).expanduser()
    return p if p.is_absolute() else (base / p)


def _bool(valor: str) -> bool:
    return _limpiar(valor).lower() in ("si", "sí", "yes", "true", "1", "s")


def cargar_config(ruta: Path) -> Config:
    ruta = Path(ruta).expanduser().resolve()
    if not ruta.is_file():
        raise ConfigError(
            f"No se encontró el archivo de configuración:\n  {ruta}\n"
            "Cópialo desde config.example.ini con el nombre config.ini y edítalo."
        )
    texto = ruta.read_bytes()
    if texto.lstrip().startswith(b"{\\rtf"):
        raise ConfigError(
            "config.ini se guardó como texto enriquecido (RTF).\n"
            "Ábrelo con TextEdit, elige Formato → Convertir a texto normal y guárdalo de nuevo."
        )

    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read_string(texto.decode("utf-8-sig"), source=str(ruta))
    except (configparser.Error, UnicodeDecodeError) as e:
        raise ConfigError(f"config.ini tiene un formato inválido: {e}") from e

    def obtener(seccion: str, clave: str, defecto: Optional[str] = None) -> str:
        valor = cp.get(seccion, clave, fallback=None)
        valor = _limpiar(valor) if valor is not None else ""
        if valor:
            return valor
        if defecto is None:
            raise ConfigError(f"Falta el valor '{clave}' en la sección [{seccion}] de config.ini.")
        return defecto

    base = ruta.parent

    rfc = obtener("general", "rfc_propio").upper().replace(" ", "")
    if not RFC_RE.match(rfc):
        raise ConfigError(
            f"El RFC '{rfc}' en config.ini (rfc_propio) no es válido.\n"
            "Escribe tu RFC con 12 o 13 caracteres, por ejemplo: LONE800101AB1"
        )

    archivo_excel = obtener("general", "archivo_excel")
    if not archivo_excel.lower().endswith(".xlsx"):
        raise ConfigError("'archivo_excel' en config.ini debe terminar en .xlsx")
    try:
        archivo_excel.format(anio=2000, bimestre="ENE-FEB")
    except (KeyError, IndexError, ValueError) as e:
        raise ConfigError(
            "'archivo_excel' solo acepta los marcadores {anio} y {bimestre}. "
            f"Revisa las llaves {{ }} en config.ini ({e})."
        ) from e

    hoja = obtener("general", "hoja", "auto")
    if hoja.lower() == "auto":
        hoja_final: Optional[str] = None
    else:
        if len(hoja) > 31 or set(hoja) & CARACTERES_PROHIBIDOS_HOJA:
            raise ConfigError("'hoja' debe tener máximo 31 caracteres y no usar [ ] : * ? / \\")
        hoja_final = hoja

    return Config(
        ruta_config=ruta,
        carpeta_facturas=_ruta(obtener("general", "carpeta_facturas"), base),
        archivo_excel=archivo_excel,
        rfc_propio=rfc,
        hoja=hoja_final,
        etiqueta_moneda=_limpiar(cp.get("formato", "etiqueta_moneda", fallback="MXN")),
        formato_fecha=obtener("formato", "formato_fecha", "d-mmm-yy"),
        carpeta_backups=_ruta(obtener("opciones", "carpeta_backups", "backups"), base),
        carpeta_logs=_ruta(obtener("opciones", "carpeta_logs", "logs"), base),
        abrir_excel=_bool(obtener("opciones", "abrir_excel_al_terminar", "si")),
    )
