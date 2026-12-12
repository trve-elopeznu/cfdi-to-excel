"""Búsqueda recursiva de XML/PDF, ignorando basura de macOS."""
from __future__ import annotations

import os
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Optional, Tuple

NOMBRES_BASURA = {".ds_store", ".localized"}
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
    extraidos: int = 0
    zips_con_error: List[Tuple[Path, str]] = field(default_factory=list)
    xml_de_zip: List[Path] = field(default_factory=list)  # el ZIP del SAT no trae PDF: no se avisa que falta


MENSAJE_PERMISOS = (
    "macOS no permite a Terminal leer la carpeta:\n  {carpeta}\n"
    "Ve a Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas "
    "(o Acceso total al disco) y activa el permiso para Terminal. "
    "Después cierra y vuelve a abrir ejecutar.command."
)


def _archivos(carpeta: Path, al_fallar: Callable[[OSError], None]) -> Iterator[Path]:
    """Archivos de la carpeta y subcarpetas, sin basura de macOS."""
    for raiz, dirs, archivos in os.walk(carpeta, onerror=al_fallar):
        dirs[:] = sorted(
            d for d in dirs
            if clave_nombre(d) not in CARPETAS_IGNORADAS and not d.startswith(".")
        )
        for nombre in sorted(archivos):
            if not es_basura(nombre):
                yield Path(raiz) / nombre


def descomprimir(zip_path: Path) -> Tuple[int, List[Path]]:
    """Extrae los .xml/.pdf del ZIP junto al ZIP sin sobrescribir.

    Devuelve cuántos extrajo y las rutas de todos los XML del ZIP (nuevos o ya extraídos antes).
    """
    extraidos = 0
    xmls: List[Path] = []
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            # ponytail: solo el nombre (sin rutas internas) → evita '../' y deja todo en una carpeta
            nombre = unicodedata.normalize("NFC", info.filename.replace("\\", "/").rsplit("/", 1)[-1])
            if (info.is_dir() or "__MACOSX" in info.filename or es_basura(nombre)
                    or Path(nombre).suffix.lower() not in (".xml", ".pdf")):
                continue
            destino = zip_path.parent / nombre
            if destino.suffix.lower() == ".xml":
                xmls.append(destino)
            if destino.exists():
                continue
            destino.write_bytes(zf.read(info))
            extraidos += 1
    return extraidos, xmls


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

    for ruta in list(_archivos(carpeta, al_fallar)):
        if ruta.suffix.lower() == ".zip":
            try:
                extraidos, del_zip = descomprimir(ruta)
                resultado.extraidos += extraidos
                resultado.xml_de_zip.extend(del_zip)
            except (zipfile.BadZipFile, OSError, RuntimeError) as e:
                resultado.zips_con_error.append((ruta, str(e)))

    for ruta in _archivos(carpeta, al_fallar):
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
