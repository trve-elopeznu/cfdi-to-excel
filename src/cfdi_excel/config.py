"""Lectura y validación de config.ini."""
from __future__ import annotations

import configparser
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .periodos import marcadores, nombre_mes

RFC_RE = re.compile(r"^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}$")
NOMBRE_EXCEL_DEFECTO = "Registro de gastos {anio}-{mes} {mes_nombre}.xlsx"


class ConfigError(Exception):
    """Error de configuración con mensaje en español para el usuario."""


@dataclass
class Config:
    ruta_config: Path
    carpeta_facturas: Path
    carpeta_excel: Path
    nombre_excel: str
    rfc_propio: str

    @property
    def carpeta_backups(self) -> Path:
        return self.ruta_config.parent / "backups"

    @property
    def carpeta_logs(self) -> Path:
        return self.ruta_config.parent / "logs"

    def ruta_excel(self, fecha: date) -> Path:
        """Un Excel por mes, siempre dentro de la carpeta destino (carpeta_excel)."""
        return self.carpeta_excel / self.nombre_excel.format(**marcadores(fecha))

    def nombre_hoja(self, fecha: date) -> str:
        return nombre_mes(fecha)


def _limpiar(valor: str) -> str:
    return valor.strip().strip("\"'").strip()


def _ruta(valor: str, base: Path) -> Path:
    p = Path(_limpiar(valor)).expanduser()
    return p if p.is_absolute() else (base / p)


def guardar_valor(ruta: Path, clave: str, valor: str) -> None:
    """Cambia una sola línea 'clave = valor' de config.ini conservando el resto del archivo."""
    texto = Path(ruta).read_text(encoding="utf-8-sig")
    patron = re.compile(rf"^(\s*{re.escape(clave)}\s*=).*$", re.MULTILINE)
    Path(ruta).write_text(patron.sub(lambda m: f"{m.group(1)} {valor}", texto, count=1), encoding="utf-8")


def cargar_config(ruta: Path) -> Config:
    ruta = Path(ruta).expanduser().resolve()
    if not ruta.is_file():
        raise ConfigError(
            f"No se encontró el archivo de configuración:\n  {ruta}\n"
            "Haz doble clic en configurar.command para crearlo."
        )
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read(ruta, encoding="utf-8-sig")
    except (configparser.Error, UnicodeDecodeError) as e:
        raise ConfigError(f"config.ini tiene un formato inválido: {e}") from e

    def obtener(clave: str) -> str:
        return _limpiar(cp.get("general", clave, fallback="") or "")

    rfc = obtener("rfc_propio").upper().replace(" ", "")
    if not RFC_RE.match(rfc):
        raise ConfigError(
            f"El RFC '{rfc}' en config.ini (rfc_propio) no es válido.\n"
            "Escribe tu RFC con 12 o 13 caracteres, por ejemplo: LONE800101AB1"
        )
    if not obtener("carpeta_facturas"):
        raise ConfigError("Falta 'carpeta_facturas' en config.ini.")

    base = ruta.parent
    carpeta_facturas = _ruta(obtener("carpeta_facturas"), base)
    # 'archivo_excel' se acepta por compatibilidad con config.ini de la v1.x (solo se usa su carpeta).
    if obtener("carpeta_excel"):
        carpeta_excel = _ruta(obtener("carpeta_excel"), base)
    elif "/" in obtener("archivo_excel"):
        carpeta_excel = _ruta(obtener("archivo_excel"), base).parent
    else:
        carpeta_excel = carpeta_facturas

    nombre_excel = obtener("nombre_excel") or NOMBRE_EXCEL_DEFECTO
    if not nombre_excel.lower().endswith(".xlsx"):
        nombre_excel += ".xlsx"
    try:
        nombre_excel.format(**marcadores(date(2000, 1, 1)))
    except (KeyError, IndexError, ValueError) as e:
        raise ConfigError(
            "'nombre_excel' solo acepta los marcadores {anio} {mes} {mes_nombre}. "
            f"Revisa las llaves {{ }} en config.ini ({e})."
        ) from e
    if "{mes" not in nombre_excel:
        raise ConfigError("'nombre_excel' debe incluir {mes} o {mes_nombre} (se crea un Excel por mes).")

    return Config(ruta, carpeta_facturas, carpeta_excel, nombre_excel, rfc)
