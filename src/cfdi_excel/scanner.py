"""Búsqueda recursiva de XML/PDF, ignorando basura de macOS."""
from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

NOMBRES_BASURA = {".ds_store", "thumbs.db", "desktop.ini", ".localized"}
CARPETAS_IGNORADAS = {"__macosx"}


class CarpetaError(Exception):
    """La carpeta de facturas no existe o no se puede leer."""


_SUFIJO_XML = re.compile(r"[\s_\-]*xml$", re.IGNORECASE)


def clave_nombre(texto: str) -> str:
    """Clave de comparación: Unicode NFC (macOS puede guardar NFD) y sin mayúsculas."""
    return unicodedata.normalize("NFC", texto).casefold()


def nombre_base(stem: str) -> str:
    """'Diurex Emplaye NOV XML' -> 'Diurex Emplaye NOV' (convención: 'Nombre XML.xml' + 'Nombre.pdf')."""
    limpio = _SUFIJO_XML.sub("", stem).strip()
    return limpio or stem.strip()


def es_basura(nombre: str) -> bool:
    return (
        nombre.lower() in NOMBRES_BASURA
        or nombre.startswith("._")
        or nombre.startswith("~$")
    )


@dataclass(frozen=True)
class ParFactura:
    xml: Path
    pdf: Optional[Path]


@dataclass
class ResultadoEscaneo:
    pares: List[ParFactura] = field(default_factory=list)
    pdfs_sin_xml: List[Path] = field(default_factory=list)
    inaccesibles: List[str] = field(default_factory=list)


MENSAJE_PERMISOS = (
    "macOS no permite a Terminal leer la carpeta:\n  {carpeta}\n"
    "Ve a Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas "
    "(o Acceso total al disco) y activa el permiso para Terminal. "
    "Después cierra y vuelve a abrir ejecutar.command."
)


def escanear(carpeta: Path) -> ResultadoEscaneo:
    carpeta = Path(carpeta).expanduser()
    if not carpeta.exists():
        raise CarpetaError(
            f"La carpeta de facturas no existe:\n  {carpeta}\n"
            "Revisa 'carpeta_facturas' en config.ini."
        )
    if not carpeta.is_dir():
        raise CarpetaError(f"La ruta de facturas no es una carpeta:\n  {carpeta}")
    try:
        with os.scandir(carpeta) as it:
            next(it, None)
    except PermissionError as e:
        raise CarpetaError(MENSAJE_PERMISOS.format(carpeta=carpeta)) from e

    resultado = ResultadoEscaneo()
    xmls: List[Path] = []
    pdfs: Dict[Tuple[str, str], Path] = {}

    def al_fallar(err: OSError) -> None:
        resultado.inaccesibles.append(f"{getattr(err, 'filename', '')}: {err.strerror}")

    for raiz, dirs, archivos in os.walk(carpeta, onerror=al_fallar):
        dirs[:] = sorted(
            d for d in dirs
            if clave_nombre(d) not in CARPETAS_IGNORADAS and not d.startswith(".")
        )
        for nombre in sorted(archivos):
            if es_basura(nombre):
                continue
            ruta = Path(raiz) / nombre
            extension = ruta.suffix.lower()
            if extension == ".xml":
                xmls.append(ruta)
            elif extension == ".pdf":
                pdfs[(clave_nombre(str(ruta.parent)), clave_nombre(ruta.stem))] = ruta

    usados = set()
    for xml in sorted(xmls, key=lambda p: clave_nombre(str(p))):
        carpeta_xml = clave_nombre(str(xml.parent))
        pdf = None
        for stem in (xml.stem, nombre_base(xml.stem)):
            clave = (carpeta_xml, clave_nombre(stem))
            if clave in pdfs:
                pdf = pdfs[clave]
                usados.add(clave)
                break
        resultado.pares.append(ParFactura(xml=xml, pdf=pdf))
    resultado.pdfs_sin_xml = sorted(
        (p for clave, p in pdfs.items() if clave not in usados), key=lambda p: clave_nombre(str(p))
    )
    return resultado
