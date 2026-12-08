"""Asistente de configuración inicial (make setup).

Pregunta la carpeta de facturas, el RFC y la ruta del Excel, escribe config.ini
conservando los comentarios del ejemplo y, opcionalmente, procesa las facturas.
"""
from __future__ import annotations

import argparse
import re
import shlex
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional

from . import RAIZ_PROYECTO
from .config import RFC_RE, ConfigError, cargar_config
from .scanner import CarpetaError, escanear

NOMBRE_EXCEL = "Registro de gastos {anio}.xlsx"

Entrada = Callable[[str], str]


def limpiar_ruta(texto: str) -> str:
    """Acepta rutas escritas o arrastradas desde Finder ('/a/Mis\\ Facturas ' o "'/a/b'")."""
    texto = texto.strip()
    if not texto:
        return ""
    if "\\" in texto or texto[0] in "'\"":
        try:
            partes = shlex.split(texto)
            if len(partes) == 1:
                texto = partes[0]
        except ValueError:
            pass
    return texto.strip().strip("\"'")


def _preguntar(entrada: Entrada, mensaje: str, defecto: str = "") -> str:
    sufijo = f" [{defecto}]" if defecto else ""
    try:
        respuesta = entrada(f"{mensaje}{sufijo}: ")
    except EOFError:
        raise SystemExit("\nConfiguración cancelada.")
    return respuesta.strip() or defecto


def _si_no(entrada: Entrada, mensaje: str, defecto: bool = True) -> bool:
    opciones = "S/n" if defecto else "s/N"
    respuesta = _preguntar(entrada, f"{mensaje} ({opciones})").lower()
    if not respuesta:
        return defecto
    return respuesta in ("s", "si", "sí", "y", "yes")


def leer_valores(ruta: Path) -> Dict[str, str]:
    valores: Dict[str, str] = {}
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"^\s*([a-z_]+)\s*=\s*(.*)$", linea)
            if m:
                valores[m.group(1)] = m.group(2).strip()
    return valores


def escribir_config(plantilla: Path, destino: Path, valores: Dict[str, str]) -> None:
    """Copia la plantilla reemplazando solo los valores indicados (conserva comentarios)."""
    texto = plantilla.read_text(encoding="utf-8-sig")
    for clave, valor in valores.items():
        patron = re.compile(rf"^(\s*{re.escape(clave)}\s*=).*$", re.MULTILINE)
        texto, n = patron.subn(lambda m, v=valor: f"{m.group(1)} {v}", texto, count=1)
        if n == 0:
            raise ValueError(f"La plantilla no tiene la clave '{clave}'")
    destino.write_text(texto, encoding="utf-8")


def pedir_carpeta(entrada: Entrada, defecto: str) -> Path:
    print("\n1) Carpeta de facturas")
    print("   Escribe la ruta o ARRASTRA la carpeta desde Finder a esta ventana y presiona Enter.")
    while True:
        texto = limpiar_ruta(_preguntar(entrada, "   Carpeta", defecto))
        if not texto:
            print("   ⚠ Debes indicar una carpeta.")
            continue
        carpeta = Path(texto).expanduser()
        carpeta = carpeta.resolve()
        if carpeta.is_dir():
            try:
                resultado = escanear(carpeta)
            except CarpetaError as e:
                print(f"   ⚠ {e}")
                continue
            sin_pdf = sum(1 for p in resultado.pares if p.pdf is None)
            print(f"   ✅ {len(resultado.pares)} XML encontrados ({sin_pdf} sin PDF).")
            return carpeta
        if carpeta.exists():
            print(f"   ⚠ No es una carpeta: {carpeta}")
            continue
        if _si_no(entrada, f"   La carpeta no existe:\n   {carpeta}\n   ¿Crearla?", False):
            carpeta.mkdir(parents=True)
            print("   ✅ Carpeta creada (todavía vacía).")
            return carpeta


def pedir_rfc(entrada: Entrada, defecto: str) -> str:
    print("\n2) Tu RFC (12 o 13 caracteres). Sirve para identificar a la contraparte de cada factura.")
    defecto = defecto if RFC_RE.match(defecto.upper()) else ""
    while True:
        rfc = _preguntar(entrada, "   RFC", defecto).upper().replace(" ", "")
        if RFC_RE.match(rfc):
            return rfc
        print("   ⚠ RFC no válido. Ejemplo: LONE871117J96")


def pedir_excel(entrada: Entrada, carpeta: Path, actual: str) -> str:
    print("\n3) ¿Dónde guardar el Excel? {anio} se reemplaza por el año (un archivo por año).")
    defecto = actual if actual and "/Users/nombre/" not in actual else str(carpeta / NOMBRE_EXCEL)
    while True:
        texto = limpiar_ruta(_preguntar(entrada, "   Excel", defecto))
        if Path(texto).expanduser().is_dir():
            texto = str(Path(texto).expanduser() / NOMBRE_EXCEL)
        if not texto.lower().endswith(".xlsx"):
            texto += ".xlsx"
        return texto


def main(argv: Optional[List[str]] = None, entrada: Entrada = input) -> int:
    ap = argparse.ArgumentParser(prog="make setup", description="Configura la herramienta de facturas.")
    ap.add_argument("--config", default=str(RAIZ_PROYECTO / "config.ini"))
    ap.add_argument("--carpeta", help="Carpeta de facturas (evita la pregunta)")
    ap.add_argument("--rfc", help="RFC propio (evita la pregunta)")
    ap.add_argument("--excel", help="Ruta del Excel (evita la pregunta)")
    ap.add_argument("--procesar", choices=("si", "no", "preguntar"), default="preguntar")
    args = ap.parse_args(argv)

    destino = Path(args.config).expanduser()
    plantilla = RAIZ_PROYECTO / "config.example.ini"
    actuales = leer_valores(destino) or leer_valores(plantilla)

    print("==================================================")
    print("  Configuración de la herramienta de facturas")
    print("==================================================")
    if destino.exists():
        print(f"Ya existe {destino.name}: presiona Enter para conservar cada valor actual.")

    carpeta_txt = args.carpeta or actuales.get("carpeta_facturas", "")
    if "/Users/nombre/" in carpeta_txt:
        carpeta_txt = ""
    if args.carpeta:
        carpeta = Path(limpiar_ruta(args.carpeta)).expanduser().resolve()
        if not carpeta.is_dir():
            print(f"❌ La carpeta no existe: {carpeta}")
            return 2
    else:
        carpeta = pedir_carpeta(entrada, carpeta_txt)

    rfc = (args.rfc or "").upper().strip()
    if args.rfc and not RFC_RE.match(rfc):
        print(f"❌ RFC no válido: {args.rfc}")
        return 2
    if not rfc:
        rfc = pedir_rfc(entrada, actuales.get("rfc_propio", ""))

    excel = limpiar_ruta(args.excel) if args.excel else pedir_excel(entrada, carpeta, actuales.get("archivo_excel", ""))

    valores = {k: v for k, v in actuales.items() if v}
    valores.update(carpeta_facturas=str(carpeta), archivo_excel=excel, rfc_propio=rfc)
    plantilla_valida = {k: v for k, v in valores.items() if re.search(rf"^\s*{k}\s*=", plantilla.read_text(encoding="utf-8"), re.M)}
    escribir_config(plantilla, destino, plantilla_valida)

    try:
        cargar_config(destino)
    except ConfigError as e:
        print(f"\n❌ La configuración no es válida:\n{e}")
        return 2

    print(f"\n✅ Configuración guardada en {destino}")
    print(f"   Facturas: {carpeta}\n   Excel:    {excel}\n   RFC:      {rfc}")

    procesar = args.procesar == "si" or (
        args.procesar == "preguntar" and _si_no(entrada, "\n¿Procesar las facturas ahora?", True)
    )
    if procesar:
        from .main import main as ejecutar_principal
        return ejecutar_principal(["--config", str(destino)])

    print("\nListo. Para procesar las facturas: doble clic en ejecutar.command (o `make ejecutar`).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
