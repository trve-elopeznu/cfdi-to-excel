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


def _zip(ruta, archivos):
    import zipfile
    with zipfile.ZipFile(ruta, "w") as zf:
        for nombre, contenido in archivos.items():
            zf.writestr(nombre, contenido)


def test_zip_se_descomprime_en_su_carpeta(tmp_path, fixtures):
    xml = (fixtures / "cfdi40_ingreso.xml").read_bytes()
    _zip(tmp_path / "Descarga SAT.ZIP", {
        "facturas/Gas NOV.xml": xml,
        "facturas/Gas NOV.pdf": b"%PDF",
        "../../fuera.xml": xml,                      # ruta peligrosa: se queda en la carpeta
        "__MACOSX/facturas/._Gas NOV.xml": b"x",     # basura de macOS
        "notas.txt": b"x",                           # no es xml/pdf
    })
    r = escanear(tmp_path)
    assert r.extraidos == 3
    assert len(r.pares) == len({p.xml for p in r.pares}) == 2  # cada XML una sola vez
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Descarga SAT.ZIP", "Gas NOV.pdf", "Gas NOV.xml", "fuera.xml"]
    assert {p.xml.name: p.pdf is not None for p in r.pares} == {"Gas NOV.xml": True, "fuera.xml": False}

    (tmp_path / "Gas NOV.pdf").write_bytes(b"%PDF editado")
    assert escanear(tmp_path).extraidos == 0            # segunda vez: no sobrescribe
    assert (tmp_path / "Gas NOV.pdf").read_bytes() == b"%PDF editado"


def test_zip_danado_no_detiene(tmp_path):
    copiar("cfdi40_ingreso.xml", tmp_path)
    (tmp_path / "roto.zip").write_bytes(b"no es un zip")
    r = escanear(tmp_path)
    assert len(r.pares) == 1
    assert [p.name for p, _ in r.zips_con_error] == ["roto.zip"]
