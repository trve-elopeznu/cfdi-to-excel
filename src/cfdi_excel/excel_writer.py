"""Escritura incremental del Excel de registro (formato idéntico al ejemplo)."""
from __future__ import annotations

import os
import shutil
import unicodedata
import warnings
import zipfile
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Optional, Set, Tuple

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.worksheet.worksheet import Worksheet

from .periodos import ORDEN_HOJAS

ENCABEZADOS = ("Fecha", "Razon Social", "RFC", "Concepto", "Subtotal", "IVA", "TOTAL")
ANCHOS = {
    "A": 9.1640625, "B": 24.83203125, "C": 14.83203125, "D": 22.83203125,
    "E": 11.1640625, "F": 10.1640625, "G": 11.5,
}
COL_UUID = 8  # columna H, oculta
HOJA_ADVERTENCIAS = "Advertencias"
HOJA_CONTROL = "_control"
HOJAS_ESPECIALES = (HOJA_ADVERTENCIAS, HOJA_CONTROL)
ENC_CONTROL = ("UUID", "Hoja", "Archivo", "Fecha de emisión", "Tipo", "Registrado el")
ENC_ADVERTENCIAS = ("Registrado el", "Tipo", "Archivo", "UUID", "Detalle")
ANCHOS_ADVERTENCIAS = {"A": 18, "B": 20, "C": 45, "D": 40, "E": 80}

_FINO = Side(style="thin")
BORDE = Border(left=_FINO, right=_FINO, top=_FINO, bottom=_FINO)
FUENTE_CALIBRI = Font(name="Calibri", size=11)
FUENTE_CALIBRI_NEGRITA = Font(name="Calibri", size=11, bold=True)
FUENTE_APTOS = Font(name="Aptos Narrow", size=12)
AMARILLO = PatternFill(fill_type="solid", fgColor="FFFFFF00")
CENTRO = Alignment(horizontal="center")
IZQUIERDA = Alignment(horizontal="left")
SIN_ALINEAR = Alignment()


class ExcelBloqueadoError(Exception):
    """El Excel está abierto en otra aplicación o no se puede escribir."""


class ExcelInvalidoError(Exception):
    """El archivo de Excel existe pero no se puede leer."""


def formato_moneda(etiqueta: str) -> str:
    """Formato contable del Excel de ejemplo con la etiqueta indicada (p. ej. "MXN")."""
    e = (etiqueta or "").replace('"', "")
    if not e:
        return '_ * #,##0.00_ ;_ * \\(#,##0.00\\)_ ;_ * "-"??_ ;_ @_ '
    return (
        f'_ * #,##0.00_)\\ "{e}"_ ;_ * \\(#,##0.00\\)\\ "{e}"_ ;'
        f'_ * "-"??_)\\ "{e}"_ ;_ @_ '
    )


@dataclass
class FilaRegistro:
    fecha: date
    razon_social: str
    rfc: str
    concepto: str
    subtotal: Decimal
    iva: Decimal
    total: Decimal
    uuid: str
    archivo: str
    tipo: str


def _clave(texto: str) -> str:
    return unicodedata.normalize("NFC", texto).casefold()


def archivo_bloqueo(ruta: Path) -> Optional[Path]:
    """Busca el archivo ~$nombre.xlsx que crea Excel (Mac y Windows) al abrir un libro."""
    carpeta = ruta.parent
    if not carpeta.is_dir():
        return None
    candidatos = {_clave("~$" + ruta.name)}
    if len(ruta.stem) > 2:
        candidatos.add(_clave("~$" + ruta.name[2:]))
    try:
        for entrada in carpeta.iterdir():
            if _clave(entrada.name) in candidatos:
                return entrada
    except OSError:
        return None
    return None


def mensaje_bloqueado(ruta: Path, bloqueo: Optional[Path] = None) -> str:
    texto = (
        f"El archivo de Excel parece estar ABIERTO:\n  {ruta}\n\n"
        "Ciérralo en Excel (Excel → Cerrar ventana, o Cmd+W) y vuelve a ejecutar la herramienta."
    )
    if bloqueo is not None:
        texto += (
            f"\n\nSi ya está cerrado y el mensaje continúa, borra el archivo oculto:\n  {bloqueo}\n"
            "(en Finder presiona Cmd+Shift+. para ver archivos ocultos)."
        )
    return texto


def verificar_disponible(ruta: Path) -> None:
    bloqueo = archivo_bloqueo(ruta)
    if bloqueo is not None:
        raise ExcelBloqueadoError(mensaje_bloqueado(ruta, bloqueo))
    if ruta.exists():
        try:
            with open(ruta, "r+b"):
                pass
        except PermissionError as e:
            raise ExcelBloqueadoError(mensaje_bloqueado(ruta)) from e


def crear_respaldo(ruta: Path, carpeta_backups: Path) -> Path:
    carpeta_backups.mkdir(parents=True, exist_ok=True)
    sello = datetime.now().strftime("%Y%m%d_%H%M")
    destino = carpeta_backups / f"{ruta.stem}_backup_{sello}.xlsx"
    n = 2
    while destino.exists():
        destino = carpeta_backups / f"{ruta.stem}_backup_{sello}_{n}.xlsx"
        n += 1
    shutil.copy2(ruta, destino)
    return destino


def _a_fecha(valor) -> Optional[date]:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return None


class LibroRegistro:
    def __init__(self, ruta: Path, formato_fecha: str = "d-mmm-yy", etiqueta_moneda: str = "MXN"):
        self.ruta = Path(ruta)
        self.formato_fecha = formato_fecha
        self.formato_moneda = formato_moneda(etiqueta_moneda)
        self.es_nuevo = not self.ruta.exists()
        self.cambios = False
        if self.es_nuevo:
            self.wb = Workbook()
            self.wb.remove(self.wb.active)
        else:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    self.wb = load_workbook(self.ruta)
            except PermissionError as e:
                raise ExcelBloqueadoError(mensaje_bloqueado(self.ruta)) from e
            except (InvalidFileException, zipfile.BadZipFile, KeyError, OSError) as e:
                raise ExcelInvalidoError(
                    f"No se pudo abrir el Excel {self.ruta}: {e}\n"
                    "Puedes restaurar un respaldo desde la carpeta backups/."
                ) from e
        self._uuids = self._leer_uuids()
        self._claves_advertencias = self._leer_advertencias()

    # ---------- lectura ----------
    def _leer_uuids(self) -> Set[str]:
        uuids: Set[str] = set()
        for ws in self.wb.worksheets:
            columna = 1 if ws.title == HOJA_CONTROL else COL_UUID
            if ws.title == HOJA_ADVERTENCIAS:
                continue
            for (valor,) in ws.iter_rows(min_row=2, min_col=columna, max_col=columna, values_only=True):
                if isinstance(valor, str) and valor.strip():
                    uuids.add(valor.strip().upper())
        return uuids

    def _leer_advertencias(self) -> Set[Tuple[str, str, str]]:
        claves: Set[Tuple[str, str, str]] = set()
        if HOJA_ADVERTENCIAS in self.wb.sheetnames:
            for fila in self.wb[HOJA_ADVERTENCIAS].iter_rows(min_row=2, max_col=5, values_only=True):
                claves.add((str(fila[1] or ""), str(fila[2] or ""), str(fila[4] or "")))
        return claves

    def contiene(self, uuid: str) -> bool:
        return uuid.strip().upper() in self._uuids

    # ---------- hojas ----------
    def _posicion_nueva_hoja(self, nombre: str) -> int:
        indice = ORDEN_HOJAS.index(nombre) if nombre in ORDEN_HOJAS else len(ORDEN_HOJAS)
        for i, existente in enumerate(self.wb.sheetnames):
            if existente in HOJAS_ESPECIALES:
                return i
            if existente in ORDEN_HOJAS and ORDEN_HOJAS.index(existente) > indice:
                return i
        return len(self.wb.sheetnames)

    def hoja_datos(self, nombre: str) -> Worksheet:
        if nombre in self.wb.sheetnames:
            ws = self.wb[nombre]
        else:
            ws = self.wb.create_sheet(nombre, self._posicion_nueva_hoja(nombre))
            self.cambios = True
        if ws.cell(1, 1).value is None:
            self._escribir_encabezado(ws)
        if ws.cell(1, COL_UUID).value is None:
            ws.cell(1, COL_UUID, "UUID")
        ws.column_dimensions["H"].hidden = True
        return ws

    def _escribir_encabezado(self, ws: Worksheet) -> None:
        for col, texto in enumerate(ENCABEZADOS, start=1):
            c = ws.cell(1, col, texto)
            c.font = FUENTE_CALIBRI_NEGRITA
            c.alignment = CENTRO
            c.border = BORDE
            if col >= 5:
                c.number_format = self.formato_moneda
        for letra, ancho in ANCHOS.items():
            ws.column_dimensions[letra].width = ancho
        self.cambios = True

    def _hoja_control(self) -> Worksheet:
        if HOJA_CONTROL in self.wb.sheetnames:
            return self.wb[HOJA_CONTROL]
        ws = self.wb.create_sheet(HOJA_CONTROL)
        ws.append(ENC_CONTROL)
        ws.sheet_state = "hidden"
        return ws

    def _hoja_advertencias(self) -> Worksheet:
        if HOJA_ADVERTENCIAS in self.wb.sheetnames:
            return self.wb[HOJA_ADVERTENCIAS]
        posicion = self.wb.sheetnames.index(HOJA_CONTROL) if HOJA_CONTROL in self.wb.sheetnames else len(self.wb.sheetnames)
        ws = self.wb.create_sheet(HOJA_ADVERTENCIAS, posicion)
        ws.append(ENC_ADVERTENCIAS)
        for celda in ws[1]:
            celda.font = FUENTE_CALIBRI_NEGRITA
            celda.border = BORDE
        for letra, ancho in ANCHOS_ADVERTENCIAS.items():
            ws.column_dimensions[letra].width = ancho
        ws.freeze_panes = "A2"
        return ws

    # ---------- escritura ----------
    def _estilos_fila(self, ws: Worksheet, fila: int) -> None:
        especificacion = (
            (FUENTE_CALIBRI, CENTRO, self.formato_fecha, None),
            (FUENTE_APTOS, SIN_ALINEAR, "General", None),
            (FUENTE_APTOS, SIN_ALINEAR, "General", None),
            (FUENTE_CALIBRI, IZQUIERDA, "General", None),
            (FUENTE_CALIBRI, CENTRO, self.formato_moneda, None),
            (FUENTE_CALIBRI, IZQUIERDA, self.formato_moneda, None),
            (FUENTE_APTOS, SIN_ALINEAR, self.formato_moneda, AMARILLO),
        )
        for col, (fuente, alineacion, formato, relleno) in enumerate(especificacion, start=1):
            c = ws.cell(fila, col)
            c.font = fuente
            c.alignment = alineacion
            c.number_format = formato
            c.border = BORDE
            if relleno is not None:
                c.fill = relleno

    @staticmethod
    def _fila_con_datos(ws: Worksheet, fila: int) -> bool:
        return any(ws.cell(fila, col).value not in (None, "") for col in range(1, ws.max_column + 1))

    def _fila_destino(self, ws: Worksheet, fecha: date) -> int:
        """Posición que mantiene el orden ascendente por fecha.

        Se inserta antes de la primera fila con fecha posterior; si no hay, justo
        después de la última fila con fecha. Las filas sin fecha (notas, totales
        manuales) se respetan y se desplazan hacia abajo.
        """
        ultima_con_fecha = 1
        for fila in range(2, ws.max_row + 1):
            valor = _a_fecha(ws.cell(fila, 1).value)
            if valor is None:
                continue
            if valor > fecha:
                return fila
            ultima_con_fecha = fila
        return ultima_con_fecha + 1

    def agregar(self, registro: FilaRegistro, nombre_hoja: str) -> int:
        ws = self.hoja_datos(nombre_hoja)
        fila = self._fila_destino(ws, registro.fecha)
        if fila <= ws.max_row and self._fila_con_datos(ws, fila):
            ws.insert_rows(fila)
        valores = (
            datetime(registro.fecha.year, registro.fecha.month, registro.fecha.day),
            registro.razon_social, registro.rfc, registro.concepto,
            registro.subtotal, registro.iva, registro.total,
        )
        for col, valor in enumerate(valores, start=1):
            ws.cell(fila, col, valor)
        ws.cell(fila, COL_UUID, registro.uuid)
        self._estilos_fila(ws, fila)

        self._hoja_control().append((
            registro.uuid, nombre_hoja, registro.archivo,
            registro.fecha.isoformat(), registro.tipo,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
        ))
        self._uuids.add(registro.uuid.upper())
        self.cambios = True
        return fila

    def agregar_advertencia(self, tipo: str, archivo: str, uuid: str, detalle: str) -> bool:
        clave = (tipo, archivo, detalle)
        if clave in self._claves_advertencias:
            return False
        self._hoja_advertencias().append(
            (datetime.now().strftime("%Y-%m-%d %H:%M"), tipo, archivo, uuid, detalle)
        )
        self._claves_advertencias.add(clave)
        self.cambios = True
        return True

    # ---------- guardado ----------
    def _activar_primera_hoja_visible(self) -> None:
        visibles = [i for i, ws in enumerate(self.wb.worksheets) if ws.sheet_state == "visible"]
        if not visibles:
            self._hoja_advertencias()
            visibles = [i for i, ws in enumerate(self.wb.worksheets) if ws.sheet_state == "visible"]
        activo = self.wb.active
        indice = self.wb.worksheets.index(activo) if activo in self.wb.worksheets else -1
        if indice not in visibles:
            indice = visibles[0]
        self.wb.active = indice
        for i, ws in enumerate(self.wb.worksheets):
            ws.sheet_view.tabSelected = i == indice

    def guardar(self, carpeta_backups: Path) -> Optional[Path]:
        """Guarda de forma atómica. Devuelve la ruta del respaldo (si había archivo previo)."""
        respaldo = None
        if not self.es_nuevo and self.ruta.exists():
            respaldo = crear_respaldo(self.ruta, carpeta_backups)
        self._activar_primera_hoja_visible()
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.ruta.with_name(f".{self.ruta.stem}.tmp-{os.getpid()}.xlsx")
        try:
            self.wb.save(temporal)
            os.replace(temporal, self.ruta)
        except PermissionError as e:
            raise ExcelBloqueadoError(mensaje_bloqueado(self.ruta)) from e
        finally:
            if temporal.exists():
                temporal.unlink()
        self.es_nuevo = False
        self.cambios = False
        return respaldo
