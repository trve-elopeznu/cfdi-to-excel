import unicodedata

from cfdi_excel.scanner import clave_nombre, escanear, nombre_base
from conftest import copiar


def test_ignora_basura_de_macos(tmp_path):
    copiar("cfdi40_ingreso.xml", tmp_path)
    (tmp_path / ".DS_Store").write_bytes(b"x")
    (tmp_path / "._cfdi40_ingreso.xml").write_bytes(b"x")
    (tmp_path / "~$algo.xml").write_bytes(b"x")
    (tmp_path / "__MACOSX").mkdir()
    copiar("cfdi40_egreso.xml", tmp_path / "__MACOSX")
    resultado = escanear(tmp_path)
    assert [p.xml.name for p in resultado.pares] == ["cfdi40_ingreso.xml"]
    assert resultado.pares[0].pdf is not None


def test_recursivo_extensiones_mayusculas_y_espacios(tmp_path):
    sub = tmp_path / "Facturas NOV - DIC" / "sub carpeta"
    copiar("cfdi40_ingreso.xml", sub, "Factura Uno.XML", con_pdf=False)
    (sub / "factura uno.PDF").write_bytes(b"%PDF")
    resultado = escanear(tmp_path)
    assert len(resultado.pares) == 1
    assert resultado.pares[0].pdf is not None


def test_pdf_faltante(tmp_path):
    copiar("cfdi40_ingreso.xml", tmp_path, con_pdf=False)
    assert escanear(tmp_path).pares[0].pdf is None


def test_convencion_nombre_xml_y_pdf_huerfano(tmp_path):
    copiar("cfdi40_ingreso.xml", tmp_path, "Diurex Emplaye NOV XML.xml", con_pdf=False)
    (tmp_path / "Diurex Emplaye NOV.pdf").write_bytes(b"%PDF")
    copiar("cfdi40_egreso.xml", tmp_path, "Envio Peluche Cut XML.xml", con_pdf=False)
    (tmp_path / "Envio Pleuche CUt.pdf").write_bytes(b"%PDF")
    r = escanear(tmp_path)
    pares = {p.xml.name: p.pdf for p in r.pares}
    assert pares["Diurex Emplaye NOV XML.xml"].name == "Diurex Emplaye NOV.pdf"
    assert pares["Envio Peluche Cut XML.xml"] is None
    assert [p.name for p in r.pdfs_sin_xml] == ["Envio Pleuche CUt.pdf"]
    assert nombre_base("Diurex Emplaye NOV XML") == "Diurex Emplaye NOV"
    assert nombre_base("XML") == "XML"


def test_empareja_nfd_con_nfc(tmp_path):
    nombre = "Factura Peña Médico"
    nfd = unicodedata.normalize("NFD", nombre)
    nfc = unicodedata.normalize("NFC", nombre)
    assert nfd != nfc
    copiar("cfdi40_ingreso.xml", tmp_path, nfd + ".xml", con_pdf=False)
    (tmp_path / (nfc.upper() + ".pdf")).write_bytes(b"%PDF")
    resultado = escanear(tmp_path)
    assert len(resultado.pares) == 1
    assert resultado.pares[0].pdf is not None
    assert clave_nombre(nfd) == clave_nombre(nfc)
