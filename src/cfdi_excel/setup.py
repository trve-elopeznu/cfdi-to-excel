"""Asistente de configuración inicial (make setup).

Pregunta la carpeta de facturas, la de los Excel y el RFC, escribe config.ini
a partir de config.example.ini y, opcionalmente, procesa las facturas.
"""
from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path
from typing import Callable, List, Optional

from . import RAIZ_PROYECTO
from .config import RFC_RE, ConfigError, cargar_config, guardar_valor
from .scanner import CarpetaError, escanear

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


def pedir_carpeta(entrada: Entrada, titulo: str, defecto: str, contar_xml: bool) -> Path:
    if titulo:
        print(f"\n{titulo}")
        print("   Escribe la ruta o ARRASTRA la carpeta desde Finder a esta ventana y presiona Enter.")
    while True:
        texto = limpiar_ruta(_preguntar(entrada, "   Carpeta", defecto))
        if not texto:
            print("   ⚠ Debes indicar una carpeta.")
            continue
        carpeta = Path(texto).expanduser().resolve()
        if carpeta.is_dir():
            if contar_xml:
                try:
                    resultado = escanear(carpeta)
                except CarpetaError as e:
                    print(f"   ⚠ {e}")
                    continue
                sin_pdf = sum(1 for p in resultado.pares if p.pdf is None and p.xml not in resultado.xml_de_zip)
                zips = f", {resultado.extraidos} descomprimidos de ZIP" if resultado.extraidos else ""
                print(f"   ✅ {len(resultado.pares)} XML encontrados ({sin_pdf} sin PDF{zips}).")
            else:
                print("   ✅ Carpeta encontrada.")
            return carpeta
        if carpeta.exists():
            print(f"   ⚠ No es una carpeta: {carpeta}")
            continue
        if _si_no(entrada, f"   La carpeta no existe:\n   {carpeta}\n   ¿Crearla?", False):
            carpeta.mkdir(parents=True)
            print("   ✅ Carpeta creada.")
            return carpeta


def pedir_rfc(entrada: Entrada, defecto: str) -> str:
    print("\n3) Tu RFC (12 o 13 caracteres). Sirve para identificar a la contraparte de cada factura.")
    defecto = defecto if RFC_RE.match(defecto.upper()) else ""
    while True:
        rfc = _preguntar(entrada, "   RFC", defecto).upper().replace(" ", "")
        if RFC_RE.match(rfc):
            return rfc
        print("   ⚠ RFC no válido. Ejemplo: LONE871117J96")


def _carpeta_argumento(valor: str, crear: bool) -> Optional[Path]:
    carpeta = Path(limpiar_ruta(valor)).expanduser().resolve()
    if not carpeta.is_dir() and crear and not carpeta.exists():
        carpeta.mkdir(parents=True)
    if not carpeta.is_dir():
        print(f"❌ La carpeta no existe: {carpeta}")
        return None
    return carpeta


def main(argv: Optional[List[str]] = None, entrada: Entrada = input) -> int:
    ap = argparse.ArgumentParser(prog="make setup", description="Configura la herramienta de facturas.")
    ap.add_argument("--config", default=str(RAIZ_PROYECTO / "config.ini"))
    ap.add_argument("--carpeta", help="Carpeta ORIGEN con las facturas (evita la pregunta)")
    ap.add_argument("--carpeta-excel", help="Carpeta DESTINO de los Excel (evita la pregunta; se crea si no existe)")
    ap.add_argument("--rfc", help="RFC propio (evita la pregunta)")
    ap.add_argument("--procesar", choices=("si", "no", "preguntar"), default="preguntar")
    args = ap.parse_args(argv)

    destino = Path(args.config).expanduser()
    plantilla = RAIZ_PROYECTO / "config.example.ini"
    actual = None
    if destino.exists():
        try:
            actual = cargar_config(destino)
        except ConfigError:
            pass  # ponytail: config inválida → se pregunta todo sin valores sugeridos

    print("==================================================")
    print("  Configuración de la herramienta de facturas")
    print("==================================================")
    if destino.exists():
        print(f"Ya existe {destino.name}: presiona Enter para conservar cada valor actual.")

    if args.carpeta:
        carpeta = _carpeta_argumento(args.carpeta, crear=False)
        if carpeta is None:
            return 2
    else:
        carpeta = pedir_carpeta(entrada, "1) ORIGEN: carpeta de facturas (XML y PDF). Se puede cambiar en cada ejecución.",
                                str(actual.carpeta_facturas) if actual else "", contar_xml=True)

    if args.carpeta_excel:
        carpeta_excel = _carpeta_argumento(args.carpeta_excel, crear=True)
        if carpeta_excel is None:
            return 2
    else:
        carpeta_excel = pedir_carpeta(entrada, "2) DESTINO: carpeta donde se guardan los Excel (uno por mes)",
                                      str(actual.carpeta_excel if actual else carpeta), contar_xml=False)

    rfc = (args.rfc or "").upper().strip()
    if args.rfc and not RFC_RE.match(rfc):
        print(f"❌ RFC no válido: {args.rfc}")
        return 2
    if not rfc:
        rfc = pedir_rfc(entrada, actual.rfc_propio if actual else "")

    destino.write_text(plantilla.read_text(encoding="utf-8"), encoding="utf-8")
    valores = {"carpeta_facturas": str(carpeta), "carpeta_excel": str(carpeta_excel), "rfc_propio": rfc}
    if actual:
        valores["nombre_excel"] = actual.nombre_excel
    for clave, valor in valores.items():
        guardar_valor(destino, clave, valor)

    try:
        cargar_config(destino)
    except ConfigError as e:
        print(f"\n❌ La configuración no es válida:\n{e}")
        return 2

    print(f"\n✅ Configuración guardada en {destino}")
    print(f"   Facturas (origen): {carpeta}")
    print(f"   Excel (destino):   {carpeta_excel}")
    print(f"   RFC:               {rfc}")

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
