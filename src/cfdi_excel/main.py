"""Punto de entrada: escanea facturas, lee CFDI y actualiza el Excel."""
from __future__ import annotations

import argparse
import logging
import subprocess
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from . import RAIZ_PROYECTO, __version__
from .config import Config, ConfigError, cargar_config, guardar_valor
from .excel_writer import (
    ExcelBloqueadoError,
    ExcelInvalidoError,
    FilaRegistro,
    LibroRegistro,
    verificar_disponible,
)
from .parser import CfdiError, Factura, asignar_contraparte, parse_cfdi
from .scanner import CarpetaError, escanear

log = logging.getLogger("cfdi_excel")

TIPOS_OMITIDOS = {"P": "Pago (complemento de pago)", "T": "Traslado"}
TIPOS_REGISTRADOS = {"I", "E"}


@dataclass
class Aviso:
    tipo: str
    archivo: str
    uuid: str
    detalle: str
    destino: Optional[Path] = None  # None = se anota en todos los Excel del proceso


@dataclass
class Resumen:
    encontradas: int = 0
    nuevas: int = 0
    ya_registradas: int = 0
    omitidas: int = 0
    errores: int = 0
    advertencias_nuevas: int = 0
    libros: List[Path] = field(default_factory=list)
    respaldos: List[Path] = field(default_factory=list)


def _configurar_salida_utf8() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


def configurar_logging(carpeta_logs: Path) -> Path:
    carpeta_logs.mkdir(parents=True, exist_ok=True)
    archivo = carpeta_logs / f"facturas_{datetime.now():%Y-%m-%d}.log"
    log.setLevel(logging.DEBUG)
    log.handlers.clear()
    manejador_archivo = logging.FileHandler(archivo, encoding="utf-8")
    manejador_archivo.setLevel(logging.DEBUG)
    manejador_archivo.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))
    consola = logging.StreamHandler(sys.stdout)
    consola.setLevel(logging.INFO)
    consola.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(manejador_archivo)
    log.addHandler(consola)
    log.propagate = False
    return archivo


def _relativa(ruta: Path, base: Path) -> str:
    try:
        return str(ruta.relative_to(base))
    except ValueError:
        return str(ruta)


def _dinero(valor: Decimal) -> str:
    return f"{valor:,.2f}"


def _avisos_de_factura(f: Factura, rel: str, destino: Path) -> List[Aviso]:
    avisos = [Aviso("Aviso del CFDI", rel, f.uuid, texto, destino) for texto in f.avisos]
    if f.rol is None:
        avisos.append(Aviso(
            "RFC no coincide", rel, f.uuid,
            f"Tu RFC no es emisor ({f.emisor_rfc}) ni receptor ({f.receptor_rfc}). "
            "Se registró usando al emisor como contraparte; revisa la fila.", destino))
    if f.moneda not in ("MXN", ""):
        tc = f" con TipoCambio {f.tipo_cambio}" if f.tipo_cambio is not None else ""
        avisos.append(Aviso(
            "Moneda extranjera", rel, f.uuid,
            f"Importes registrados en {f.moneda}{tc} (sin convertir a MXN): "
            f"Subtotal {_dinero(f.subtotal)}, Total {_dinero(f.total)}", destino))
    if f.tipo == "E":
        avisos.append(Aviso(
            "Nota de crédito", rel, f.uuid,
            "Comprobante de Egreso registrado con importes en negativo", destino))
    elif f.tipo not in TIPOS_REGISTRADOS:
        avisos.append(Aviso(
            "Tipo de comprobante", rel, f.uuid,
            f"Tipo {f.tipo_descripcion} ({f.tipo}) registrado como ingreso; verifica si corresponde", destino))
    if f.iva_retenido or f.isr_retenido:
        log.debug("  retenciones en %s: IVA ret %s, ISR ret %s (no se suman al IVA)", rel, f.iva_retenido, f.isr_retenido)
    return avisos


def ejecutar(cfg: Config) -> Resumen:
    resumen = Resumen()
    escaneo = escanear(cfg.carpeta_facturas)
    resumen.encontradas = len(escaneo.pares)
    log.info("Carpeta de facturas: %s", cfg.carpeta_facturas)
    log.info("Se encontraron %d archivo(s) XML.\n", resumen.encontradas)

    avisos: List[Aviso] = [Aviso("Carpeta sin acceso", texto, "", "No se pudo leer esta carpeta") for texto in escaneo.inaccesibles]
    for pdf in escaneo.pdfs_sin_xml:
        rel = _relativa(pdf, cfg.carpeta_facturas)
        log.warning("  ⚠ PDF sin XML: %s", rel)
        avisos.append(Aviso("PDF sin XML", rel, "", "No hay un XML con el mismo nombre (¿nombre mal escrito?)"))
    pendientes: Dict[Path, List[Tuple[FilaRegistro, str]]] = OrderedDict()
    vistos: Dict[str, str] = {}

    for par in escaneo.pares:
        rel = _relativa(par.xml, cfg.carpeta_facturas)
        try:
            factura = parse_cfdi(par.xml)
        except CfdiError as e:
            resumen.errores += 1
            log.error("  ✖ ERROR en %s: %s", rel, e)
            avisos.append(Aviso("Error", rel, "", str(e)))
            continue
        except Exception as e:  # noqa: BLE001 - nunca detener el proceso por un archivo
            resumen.errores += 1
            log.exception("  ✖ ERROR inesperado en %s", rel)
            avisos.append(Aviso("Error", rel, "", f"Error inesperado: {e}"))
            continue

        destino = cfg.ruta_excel(factura.fecha)
        hoja = cfg.nombre_hoja(factura.fecha)

        if par.pdf is None:
            log.warning("  ⚠ Falta el PDF de %s", rel)
            avisos.append(Aviso("PDF faltante", rel, factura.uuid, "No se encontró el PDF con el mismo nombre", destino))

        if factura.tipo in TIPOS_OMITIDOS:
            resumen.omitidas += 1
            log.info("  – Omitida (%s): %s", TIPOS_OMITIDOS[factura.tipo], rel)
            avisos.append(Aviso("Omitida", rel, factura.uuid,
                                f"Comprobante de {TIPOS_OMITIDOS[factura.tipo]}: no se registra en el Excel", destino))
            continue

        if factura.uuid in vistos:
            resumen.ya_registradas += 1
            log.warning("  ⚠ %s tiene el mismo UUID que %s; se ignora el duplicado", rel, vistos[factura.uuid])
            avisos.append(Aviso("UUID duplicado", rel, factura.uuid, f"Mismo UUID que {vistos[factura.uuid]}", destino))
            continue
        vistos[factura.uuid] = rel

        asignar_contraparte(factura, cfg.rfc_propio)
        avisos.extend(_avisos_de_factura(factura, rel, destino))

        signo = Decimal(-1) if factura.tipo == "E" else Decimal(1)
        fila = FilaRegistro(
            fecha=factura.fecha.date(),
            razon_social=factura.contraparte_nombre,
            rfc=factura.contraparte_rfc,
            concepto=factura.concepto,
            subtotal=factura.subtotal * signo,
            iva=factura.iva * signo,
            total=factura.total * signo,
            uuid=factura.uuid,
            archivo=rel,
            tipo=factura.tipo,
        )
        pendientes.setdefault(destino, []).append((fila, hoja))

    destinos = list(pendientes)
    for aviso in avisos:
        if aviso.destino is not None and aviso.destino not in destinos:
            destinos.append(aviso.destino)
    if not destinos and avisos:
        destinos.append(cfg.ruta_excel(datetime.now()))

    for destino in destinos:  # comprobar todos antes de modificar cualquiera
        verificar_disponible(destino)

    for destino in destinos:
        libro = LibroRegistro(destino, cfg.formato_fecha, cfg.etiqueta_moneda)
        filas = sorted(pendientes.get(destino, []), key=lambda x: x[0].fecha)
        for fila, hoja in filas:
            if libro.contiene(fila.uuid):
                resumen.ya_registradas += 1
                log.debug("  = Ya registrada: %s (%s)", fila.archivo, fila.uuid)
                continue
            libro.agregar(fila, hoja)
            resumen.nuevas += 1
            log.info("  ✔ Nueva [%s] %s  %-30s  %s  (%s)",
                     hoja, fila.fecha.strftime("%d/%m/%Y"), fila.razon_social[:30], _dinero(fila.total), fila.archivo)
        for aviso in avisos:
            if aviso.destino in (None, destino):
                if libro.agregar_advertencia(aviso.tipo, aviso.archivo, aviso.uuid, aviso.detalle):
                    resumen.advertencias_nuevas += 1
        if libro.cambios:
            respaldo = libro.guardar(cfg.carpeta_backups)
            resumen.libros.append(destino)
            if respaldo:
                resumen.respaldos.append(respaldo)
                log.info("\nRespaldo creado: %s", respaldo)
            log.info("Excel actualizado: %s", destino)
        else:
            log.info("\nSin cambios en: %s", destino)
    return resumen


def imprimir_resumen(r: Resumen, archivo_log: Path) -> None:
    linea = "=" * 56
    log.info("\n%s\n  RESUMEN: %d facturas nuevas, %d omitidas, %d errores\n%s",
             linea, r.nuevas, r.omitidas + r.ya_registradas, r.errores, linea)
    log.info("  XML encontrados ........... %d", r.encontradas)
    log.info("  Nuevas agregadas .......... %d", r.nuevas)
    log.info("  Ya estaban registradas .... %d", r.ya_registradas)
    log.info("  Omitidas (pago/traslado) .. %d", r.omitidas)
    log.info("  Errores ................... %d", r.errores)
    log.info("  Advertencias nuevas ....... %d  (ver hoja 'Advertencias')", r.advertencias_nuevas)
    log.info("  Detalle completo en: %s\n%s", archivo_log, linea)


def abrir_excels(libros: List[Path]) -> None:
    """Abre a la vez todos los Excel creados o modificados para revisarlos."""
    if sys.platform != "darwin":
        return
    log.info("\nAbriendo %d Excel para revisión: %s", len(libros), ", ".join(p.name for p in libros))
    subprocess.run(["open", *[str(p) for p in sorted(libros)]], check=False)


def elegir_carpeta(cfg: Config, args: argparse.Namespace, entrada: Callable[[str], str]) -> Optional[Path]:
    """Carpeta de facturas de esta corrida: --carpeta, o preguntada (Enter = la última usada).

    La elegida se guarda en config.ini como 'carpeta_facturas' para proponerla la próxima vez.
    """
    from .setup import limpiar_ruta, pedir_carpeta

    if args.carpeta:
        carpeta = Path(limpiar_ruta(args.carpeta)).expanduser().resolve()
        if not carpeta.is_dir():
            print(f"\n❌ La carpeta de facturas no existe:\n  {carpeta}\n")
            return None
    elif args.preguntar_carpeta:
        anterior = cfg.carpeta_facturas
        print("\n¿Qué carpeta de facturas quieres procesar?")
        print(f"   Última usada: {anterior}")
        print("   • Presiona Enter para usar la misma, o")
        print("   • ARRASTRA aquí la carpeta del mes (desde Finder) y presiona Enter.")
        carpeta = pedir_carpeta(entrada, "", str(anterior) if anterior.is_dir() else "", contar_xml=True)
    else:
        return cfg.carpeta_facturas
    if carpeta != cfg.carpeta_facturas:
        guardar_valor(cfg.ruta_config, "carpeta_facturas", str(carpeta))
    return carpeta


def main(argv: Optional[List[str]] = None, entrada: Callable[[str], str] = input) -> int:
    _configurar_salida_utf8()
    ap = argparse.ArgumentParser(prog="cfdi_excel", description="Registra facturas CFDI (XML) en Excel.")
    ap.add_argument("--config", default=str(RAIZ_PROYECTO / "config.ini"), help="Ruta de config.ini")
    ap.add_argument("--no-abrir", action="store_true", help="No abrir el Excel al terminar")
    ap.add_argument("--carpeta", help="Carpeta de facturas a procesar (se recuerda para la próxima vez)")
    ap.add_argument("--preguntar-carpeta", action="store_true",
                    help="Preguntar la carpeta de facturas (Enter = la última usada)")
    ap.add_argument("--version", action="version", version=f"cfdi_excel {__version__}")
    args = ap.parse_args(argv)

    try:
        cfg = cargar_config(Path(args.config))
    except ConfigError as e:
        print(f"\n❌ Problema con la configuración:\n{e}\n")
        return 2

    try:
        carpeta = elegir_carpeta(cfg, args, entrada)
    except (KeyboardInterrupt, SystemExit):
        print("\nCancelado. No se procesó nada.")
        return 130
    if carpeta is None:
        return 2
    cfg.carpeta_facturas = carpeta

    archivo_log = configurar_logging(cfg.carpeta_logs)
    log.debug("==== Inicio versión %s, config %s ====", __version__, cfg.ruta_config)
    try:
        resumen = ejecutar(cfg)
    except CarpetaError as e:
        log.error("\n❌ %s\n", e)
        return 2
    except ExcelBloqueadoError as e:
        log.error("\n❌ %s\n\nNo se modificó ningún archivo.", e)
        return 3
    except ExcelInvalidoError as e:
        log.error("\n❌ %s\n", e)
        return 4
    except Exception:  # noqa: BLE001
        log.exception("\n❌ Error inesperado. Envía la carpeta logs/ a soporte.")
        return 1

    imprimir_resumen(resumen, archivo_log)
    if cfg.abrir_excel and not args.no_abrir and resumen.libros:
        abrir_excels(resumen.libros)
    return 0
