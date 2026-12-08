"""Lectura de CFDI 3.3 y 4.0 con xml.etree.ElementTree (montos con Decimal)."""
from __future__ import annotations

import hashlib
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import List, Optional

from .scanner import nombre_base

NS_POR_VERSION = {
    "3.3": "http://www.sat.gob.mx/cfd/3",
    "4.0": "http://www.sat.gob.mx/cfd/4",
}
NS_TFD = "http://www.sat.gob.mx/TimbreFiscalDigital"
IMPUESTO_ISR = "001"
IMPUESTO_IVA = "002"
CENTAVO = Decimal("0.01")
CERO = Decimal("0.00")

TIPOS = {"I": "Ingreso", "E": "Egreso", "T": "Traslado", "N": "Nómina", "P": "Pago"}


class CfdiError(Exception):
    """El archivo no es un CFDI válido o no se pudo leer."""


@dataclass
class Factura:
    archivo: Path
    concepto: str
    version: str
    uuid: str
    uuid_sintetico: bool
    fecha: datetime
    tipo: str
    moneda: str
    tipo_cambio: Optional[Decimal]
    subtotal: Decimal
    descuento: Decimal
    iva: Decimal
    total: Decimal
    iva_retenido: Decimal
    isr_retenido: Decimal
    emisor_rfc: str
    emisor_nombre: str
    receptor_rfc: str
    receptor_nombre: str
    rol: Optional[str] = None  # "emitida", "recibida" o None si el RFC no coincide
    contraparte_rfc: str = ""
    contraparte_nombre: str = ""
    avisos: List[str] = field(default_factory=list)

    @property
    def tipo_descripcion(self) -> str:
        return TIPOS.get(self.tipo, self.tipo or "desconocido")


def _nfc(texto: Optional[str]) -> str:
    return unicodedata.normalize("NFC", (texto or "").strip())


def _monto(valor: Optional[str], campo: str, requerido: bool = True) -> Decimal:
    if valor is None or valor.strip() == "":
        if requerido:
            raise CfdiError(f"Falta el atributo {campo}")
        return CERO
    try:
        return Decimal(valor.strip()).quantize(CENTAVO, rounding=ROUND_HALF_UP)
    except InvalidOperation as e:
        raise CfdiError(f"El atributo {campo} no es un número válido: {valor!r}") from e


def _fecha(valor: Optional[str]) -> datetime:
    if not valor:
        raise CfdiError("Falta el atributo Fecha")
    texto = valor.strip()
    for formato in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto[: len("2000-01-01T00:00:00")], formato)
        except ValueError:
            continue
    raise CfdiError(f"El atributo Fecha no tiene un formato válido: {valor!r}")


def _detectar_version(raiz: ET.Element) -> tuple:
    if not raiz.tag.startswith("{") or not raiz.tag.endswith("}Comprobante"):
        raise CfdiError("El XML no es un CFDI (no tiene el nodo cfdi:Comprobante)")
    ns = raiz.tag[1: raiz.tag.index("}")]
    version = (raiz.get("Version") or raiz.get("version") or "").strip()
    esperado = NS_POR_VERSION.get(version)
    if esperado is None:
        raise CfdiError(f"Versión de CFDI no soportada: {version or 'sin versión'} (se aceptan 3.3 y 4.0)")
    if esperado != ns:
        raise CfdiError(f"El namespace {ns} no corresponde a la versión {version}")
    return version, ns


def _clave_sintetica(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:32].upper()
    return f"SIN-UUID-{digest}"


def parse_cfdi(path: Path) -> Factura:
    path = Path(path)
    try:
        arbol = ET.parse(str(path))
    except ET.ParseError as e:
        raise CfdiError(f"XML mal formado: {e}") from e
    except OSError as e:
        raise CfdiError(f"No se pudo leer el archivo: {e}") from e

    raiz = arbol.getroot()
    version, ns = _detectar_version(raiz)
    q = lambda nombre: f"{{{ns}}}{nombre}"  # noqa: E731

    emisor = raiz.find(q("Emisor"))
    receptor = raiz.find(q("Receptor"))
    if emisor is None or receptor is None:
        raise CfdiError("El CFDI no tiene Emisor o Receptor")

    iva = CERO
    iva_retenido = CERO
    isr_retenido = CERO
    impuestos = raiz.find(q("Impuestos"))  # solo nivel comprobante (hijo directo)
    if impuestos is not None:
        for traslado in impuestos.findall(f"{q('Traslados')}/{q('Traslado')}"):
            if traslado.get("Impuesto") == IMPUESTO_IVA:
                # Exento no trae Importe; tasa 0% trae Importe 0
                iva += _monto(traslado.get("Importe"), "Traslado@Importe", requerido=False)
        for retencion in impuestos.findall(f"{q('Retenciones')}/{q('Retencion')}"):
            importe = _monto(retencion.get("Importe"), "Retencion@Importe", requerido=False)
            if retencion.get("Impuesto") == IMPUESTO_IVA:
                iva_retenido += importe
            elif retencion.get("Impuesto") == IMPUESTO_ISR:
                isr_retenido += importe

    avisos: List[str] = []
    timbre = next(raiz.iter(f"{{{NS_TFD}}}TimbreFiscalDigital"), None)
    uuid = (timbre.get("UUID") or "").strip().upper() if timbre is not None else ""
    uuid_sintetico = False
    if not uuid:
        uuid = _clave_sintetica(path)
        uuid_sintetico = True
        avisos.append("El CFDI no tiene Timbre Fiscal (UUID); se usó una huella del archivo para evitar duplicados")

    tipo_cambio_txt = raiz.get("TipoCambio")
    tipo_cambio = None
    if tipo_cambio_txt:
        try:
            tipo_cambio = Decimal(tipo_cambio_txt.strip())
        except InvalidOperation:
            avisos.append(f"TipoCambio inválido: {tipo_cambio_txt!r}")

    return Factura(
        archivo=path,
        concepto=_nfc(nombre_base(path.stem)),
        version=version,
        uuid=uuid,
        uuid_sintetico=uuid_sintetico,
        fecha=_fecha(raiz.get("Fecha")),
        tipo=(raiz.get("TipoDeComprobante") or "").strip().upper(),
        moneda=(raiz.get("Moneda") or "MXN").strip().upper(),
        tipo_cambio=tipo_cambio,
        subtotal=_monto(raiz.get("SubTotal"), "SubTotal"),
        descuento=_monto(raiz.get("Descuento"), "Descuento", requerido=False),
        iva=iva,
        total=_monto(raiz.get("Total"), "Total"),
        iva_retenido=iva_retenido,
        isr_retenido=isr_retenido,
        emisor_rfc=_nfc(emisor.get("Rfc")).upper(),
        emisor_nombre=_nfc(emisor.get("Nombre")),
        receptor_rfc=_nfc(receptor.get("Rfc")).upper(),
        receptor_nombre=_nfc(receptor.get("Nombre")),
        avisos=avisos,
    )


def asignar_contraparte(factura: Factura, rfc_propio: str) -> Factura:
    """Si yo emití, la contraparte es el receptor; si yo recibí, es el emisor.

    Si el RFC propio no aparece, se usa el emisor como contraparte y rol=None.
    """
    rfc = rfc_propio.strip().upper()
    if factura.emisor_rfc == rfc:
        factura.rol = "emitida"
        factura.contraparte_rfc, factura.contraparte_nombre = factura.receptor_rfc, factura.receptor_nombre
    elif factura.receptor_rfc == rfc:
        factura.rol = "recibida"
        factura.contraparte_rfc, factura.contraparte_nombre = factura.emisor_rfc, factura.emisor_nombre
    else:
        factura.rol = None
        factura.contraparte_rfc, factura.contraparte_nombre = factura.emisor_rfc, factura.emisor_nombre
    return factura
