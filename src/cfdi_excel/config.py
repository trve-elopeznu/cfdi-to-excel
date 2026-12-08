"""Lectura y validación de config.ini."""
from __future__ import annotations

import configparser
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional

from .periodos import marcadores, nombre_mes

RFC_RE = re.compile(r"^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}$")
CARACTERES_PROHIBIDOS_HOJA = set('[]:*?/\\')
NOMBRE_EXCEL_DEFECTO = "Registro de gastos {anio}-{mes} {mes_nombre}.xlsx"
COMILLAS = "\"'“”‘’«»"


class ConfigError(Exception):
    """Error de configuración con mensaje en español para el usuario."""


@dataclass
class Config:
    ruta_config: Path
    carpeta_facturas: Path
    carpeta_excel: Path
    nombre_excel: str
    rfc_propio: str
    hoja: Optional[str]
    etiqueta_moneda: str
    formato_fecha: str
    carpeta_backups: Path
    carpeta_logs: Path
    abrir_excel: bool

    def ruta_excel(self, fecha: date) -> Path:
        """Un Excel por mes, siempre dentro de la carpeta destino (carpeta_excel)."""
        return self.carpeta_excel / self.nombre_excel.format(**marcadores(fecha))

    def nombre_hoja(self, fecha: date) -> str:
        return self.hoja or nombre_mes(fecha)


def _limpiar(valor: str) -> str:
    return valor.strip().strip(COMILLAS).strip()


def _ruta(valor: str, base: Path) -> Path:
    p = Path(_limpiar(valor)).expanduser()
    return p if p.is_absolute() else (base / p)


def _bool(valor: str) -> bool:
    return _limpiar(valor).lower() in ("si", "sí", "yes", "true", "1", "s")


def guardar_valor(ruta: Path, clave: str, valor: str) -> None:
    """Cambia una sola línea 'clave = valor' de config.ini conservando el resto del archivo."""
    texto = Path(ruta).read_text(encoding="utf-8-sig")
    patron = re.compile(rf"^(\s*{re.escape(clave)}\s*=).*$", re.MULTILINE)
    texto, n = patron.subn(lambda m: f"{m.group(1)} {valor}", texto, count=1)
    if n == 0:
        texto = re.sub(r"^\[general\]\s*$", lambda m: f"{m.group(0)}\n{clave} = {valor}", texto, count=1, flags=re.M)
    Path(ruta).write_text(texto, encoding="utf-8")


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

    # 'archivo_excel' se acepta por compatibilidad con config.ini de la v1.x (solo se usa el nombre).
    carpeta_facturas = _ruta(obtener("general", "carpeta_facturas"), base)
    archivo_antiguo = _limpiar(cp.get("general", "archivo_excel", fallback="") or "")
    carpeta_excel_txt = _limpiar(cp.get("general", "carpeta_excel", fallback="") or "")
    if carpeta_excel_txt:
        carpeta_excel = _ruta(carpeta_excel_txt, base)
    elif archivo_antiguo and "/" in archivo_antiguo:
        carpeta_excel = _ruta(archivo_antiguo, base).parent
    else:
        carpeta_excel = carpeta_facturas
    if carpeta_excel.exists() and not carpeta_excel.is_dir():
        raise ConfigError(f"'carpeta_excel' no es una carpeta: {carpeta_excel}")

    nombre_excel = _limpiar(cp.get("general", "nombre_excel", fallback="") or "") or NOMBRE_EXCEL_DEFECTO
    nombre_excel = nombre_excel.replace("\\", "/").rsplit("/", 1)[-1]
    if not nombre_excel.lower().endswith(".xlsx"):
        nombre_excel += ".xlsx"
    try:
        nombre_excel.format(**marcadores(date(2000, 1, 1)))
    except (KeyError, IndexError, ValueError) as e:
        raise ConfigError(
            "'nombre_excel' solo acepta los marcadores {anio} {mes} {mes_nombre} {mes_completo} {bimestre}. "
            f"Revisa las llaves {{ }} en config.ini ({e})."
        ) from e
    if "{mes" not in nombre_excel:
        raise ConfigError("'nombre_excel' debe incluir {mes}, {mes_nombre} o {mes_completo} (se crea un Excel por mes).")

    hoja = obtener("general", "hoja", "auto")
    if hoja.lower() == "auto":
        hoja_final: Optional[str] = None
    else:
        if len(hoja) > 31 or set(hoja) & CARACTERES_PROHIBIDOS_HOJA:
            raise ConfigError("'hoja' debe tener máximo 31 caracteres y no usar [ ] : * ? / \\")
        hoja_final = hoja

    return Config(
        ruta_config=ruta,
        carpeta_facturas=carpeta_facturas,
        carpeta_excel=carpeta_excel,
        nombre_excel=nombre_excel,
        rfc_propio=rfc,
        hoja=hoja_final,
        etiqueta_moneda=_limpiar(cp.get("formato", "etiqueta_moneda", fallback="MXN")),
        formato_fecha=obtener("formato", "formato_fecha", "d-mmm-yy"),
        carpeta_backups=_ruta(obtener("opciones", "carpeta_backups", "backups"), base),
        carpeta_logs=_ruta(obtener("opciones", "carpeta_logs", "logs"), base),
        abrir_excel=_bool(obtener("opciones", "abrir_excel_al_terminar", "si")),
    )
