from decimal import Decimal

import pytest

from cfdi_excel.parser import CfdiError, asignar_contraparte, parse_cfdi

RFC = "LONE800101AB1"


def test_cfdi40_ingreso_iva_solo_nivel_comprobante(fixtures):
    f = parse_cfdi(fixtures / "cfdi40_ingreso.xml")
    assert f.version == "4.0"
    assert f.uuid == "11111111-1111-4111-8111-111111111111"
    assert (f.subtotal, f.iva, f.total) == (Decimal("1000.00"), Decimal("160.00"), Decimal("1160.00"))
    assert f.fecha.date().isoformat() == "2026-11-15"
    assert f.concepto == "cfdi40_ingreso"
    asignar_contraparte(f, RFC)
    assert f.rol == "recibida"
    assert f.contraparte_rfc == "AAA010101AAA"
    assert f.contraparte_nombre == "PROVEEDOR DE PRUEBA SA DE CV"


def test_cfdi33_emitida_retenciones_no_suman_iva(fixtures):
    f = parse_cfdi(fixtures / "cfdi33_emitida_retenciones.xml")
    assert f.version == "3.3"
    assert f.iva == Decimal("800.00")
    assert f.iva_retenido == Decimal("533.33")
    assert f.isr_retenido == Decimal("500.00")
    asignar_contraparte(f, RFC.lower())
    assert f.rol == "emitida"
    assert f.contraparte_nombre == "COMERCIALIZADORA ÁGUILA Y PEÑA SA DE CV"


def test_egreso(fixtures):
    f = parse_cfdi(fixtures / "cfdi40_egreso.xml")
    assert f.tipo == "E"
    assert f.total == Decimal("232.00")


def test_sin_iva_exento_y_tasa_cero(fixtures):
    f = parse_cfdi(fixtures / "cfdi40_sin_iva.xml")
    assert f.iva == Decimal("0.00")
    assert f.total == Decimal("500.00")


def test_moneda_extranjera_e_ieps_no_es_iva(fixtures):
    f = parse_cfdi(fixtures / "cfdi40_usd.xml")
    assert f.moneda == "USD"
    assert f.tipo_cambio == Decimal("17.50")
    assert f.iva == Decimal("16.00")


def test_pago(fixtures):
    assert parse_cfdi(fixtures / "cfdi40_pago.xml").tipo == "P"


@pytest.mark.parametrize("archivo", ["malformado.xml", "no_cfdi.xml"])
def test_invalidos_lanzan_cfdierror(fixtures, archivo):
    with pytest.raises(CfdiError):
        parse_cfdi(fixtures / archivo)


def test_rfc_que_no_coincide(fixtures):
    f = asignar_contraparte(parse_cfdi(fixtures / "cfdi40_ingreso.xml"), "XYZ010101AB1")
    assert f.rol is None
    assert f.contraparte_rfc == "AAA010101AAA"


def test_sin_timbre_usa_huella(tmp_path, fixtures):
    texto = (fixtures / "cfdi40_ingreso.xml").read_text(encoding="utf-8")
    inicio = texto.index("<cfdi:Complemento>")
    fin = texto.index("</cfdi:Complemento>") + len("</cfdi:Complemento>")
    xml = tmp_path / "sin_timbre.xml"
    xml.write_text(texto[:inicio] + texto[fin:], encoding="utf-8")
    f = parse_cfdi(xml)
    assert f.uuid_sintetico and f.uuid.startswith("SIN-UUID-")
    assert parse_cfdi(xml).uuid == f.uuid
