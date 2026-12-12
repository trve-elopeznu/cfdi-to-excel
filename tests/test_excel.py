from pathlib import Path
import unicodedata
from datetime import datetime
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from cfdi_excel.config import cargar_config
from cfdi_excel.excel_writer import COL_UUID, ExcelBloqueadoError
from cfdi_excel.main import ejecutar, main
from conftest import EXCEL_EJEMPLO, copiar

VALIDAS = ["cfdi40_ingreso.xml", "cfdi33_emitida_retenciones.xml", "cfdi40_egreso.xml",
           "cfdi40_sin_iva.xml", "cfdi40_usd.xml"]


def poblar(carpeta, incluir_invalidos=True):
    for nombre in VALIDAS + ["cfdi40_pago.xml"]:
        copiar(nombre, carpeta, con_pdf=nombre != "cfdi40_usd.xml")
    if incluir_invalidos:
        copiar("malformado.xml", carpeta)
        copiar("no_cfdi.xml", carpeta, con_pdf=False)


def filas(ws):
    return [r for r in ws.iter_rows(min_row=2, max_col=8, values_only=True) if r[0] is not None]


def test_proceso_completo_un_excel_por_mes(entorno):
    poblar(entorno["carpeta"])
    r = ejecutar(cargar_config(entorno["config"]))
    assert (r.nuevas, r.omitidas, r.errores) == (5, 1, 2)
    assert sorted(r.libros) == [entorno["excel"], entorno["excel_dic"]]
    assert entorno["excel"].parent.name == "Gastos_Facturados"  # carpeta destino, no la de facturas
    assert not list(entorno["carpeta"].parent.rglob("*.xlsx"))

    dic = load_workbook(entorno["excel_dic"])
    assert dic.sheetnames == ["DIC", "Advertencias", "_control"]
    emitida = filas(dic["DIC"])[0]
    assert emitida[1] == "COMERCIALIZADORA ÁGUILA Y PEÑA SA DE CV"
    assert (emitida[4], emitida[5], emitida[6]) == (5000, 800, Decimal("4766.67").__float__())

    wb = load_workbook(entorno["excel"])
    assert wb.sheetnames == ["NOV", "Advertencias", "_control"]
    assert wb["_control"].sheet_state == "hidden"
    ws = wb["NOV"]
    datos = filas(ws)
    fechas = [d[0] for d in datos]
    assert fechas == sorted(fechas)
    assert [d[3] for d in datos] == ["cfdi40_sin_iva", "cfdi40_ingreso", "cfdi40_egreso", "cfdi40_usd"]
    egreso = datos[2]
    assert (egreso[4], egreso[5], egreso[6]) == (-200, -32, -232)
    assert ws.column_dimensions["H"].hidden

    tipos = {row[1] for row in wb["Advertencias"].iter_rows(min_row=2, values_only=True)}
    assert {"Error", "Omitida", "Moneda extranjera", "Nota de crédito", "PDF faltante"} <= tipos


def test_doble_ejecucion_no_duplica(entorno):
    poblar(entorno["carpeta"])
    cfg = cargar_config(entorno["config"])
    ejecutar(cfg)
    adv_antes = load_workbook(entorno["excel"])["Advertencias"].max_row
    r2 = ejecutar(cfg)
    assert r2.nuevas == 0 and r2.ya_registradas == 5
    assert r2.respaldos == []  # nada cambió: no se reescribe ni respalda
    wb = load_workbook(entorno["excel"])
    assert len(filas(wb["NOV"])) == 4
    assert wb["Advertencias"].max_row == adv_antes


def test_incremental_respeta_trabajo_manual_y_respalda(entorno):
    copiar("cfdi40_ingreso.xml", entorno["carpeta"])
    copiar("cfdi40_usd.xml", entorno["carpeta"])
    cfg = cargar_config(entorno["config"])
    ejecutar(cfg)

    wb = load_workbook(entorno["excel"])
    ws = wb["NOV"]
    ws["I2"] = "nota manual"            # fila de cfdi40_ingreso (15-nov)
    ws["B3"] = "NOMBRE CORREGIDO A MANO"  # fila de la factura en USD (25-nov)
    wb.save(entorno["excel"])

    copiar("cfdi40_sin_iva.xml", entorno["carpeta"])  # 05-nov: va antes de todo
    r = ejecutar(cfg)
    assert r.nuevas == 1 and len(r.respaldos) == 1
    assert r.respaldos[0].parent.name == "backups"
    assert r.respaldos[0].name.startswith("Registro de gastos 2026-11 NOV_backup_")

    ws = load_workbook(entorno["excel"])["NOV"]
    assert ws["D2"].value == "cfdi40_sin_iva"
    assert ws["D3"].value == "cfdi40_ingreso" and ws["I3"].value == "nota manual"
    assert ws["B4"].value == "NOMBRE CORREGIDO A MANO"


def test_formato_identico_al_ejemplo(entorno):
    if not EXCEL_EJEMPLO.exists():
        pytest.skip("No está el Excel de ejemplo")
    copiar("cfdi40_ingreso.xml", entorno["carpeta"])
    ejecutar(cargar_config(entorno["config"]))
    ej = load_workbook(EXCEL_EJEMPLO).active
    ws = load_workbook(entorno["excel"])["NOV"]
    assert ws.title == "NOV"  # el ejemplo era bimestral (NOV-DIC); ahora es una hoja por mes
    for col in "ABCDEFG":
        assert ws[f"{col}1"].value == ej[f"{col}1"].value
        assert ws.column_dimensions[col].width == pytest.approx(ej.column_dimensions[col].width)
        for fila in (1, 2):
            a, b = ws[f"{col}{fila}"], ej[f"{col}{fila}"]
            assert a.number_format == b.number_format.replace('"PLN"', '"MXN"'), f"{col}{fila}"
            assert (a.font.name, a.font.sz, bool(a.font.b)) == (b.font.name, b.font.sz, bool(b.font.b)), f"{col}{fila}"
            assert a.alignment.horizontal == b.alignment.horizontal, f"{col}{fila}"
            assert a.border.bottom.style == b.border.bottom.style == "thin"
            assert (a.fill.fill_type, a.fill.fgColor.rgb if a.fill.fill_type else None) == \
                   (b.fill.fill_type, b.fill.fgColor.rgb if b.fill.fill_type else None), f"{col}{fila}"
    assert isinstance(ws["A2"].value, datetime)


def test_nombres_nfd_y_nfc(entorno):
    nfd = unicodedata.normalize("NFD", "Factura Ñandú Peña")
    copiar("cfdi40_ingreso.xml", entorno["carpeta"], nfd + ".xml", con_pdf=False)
    (entorno["carpeta"] / (unicodedata.normalize("NFC", "Factura Ñandú Peña") + ".pdf")).write_bytes(b"%PDF")
    r = ejecutar(cargar_config(entorno["config"]))
    assert r.nuevas == 1
    wb = load_workbook(entorno["excel"])
    assert wb["NOV"]["D2"].value == unicodedata.normalize("NFC", "Factura Ñandú Peña")
    assert "Advertencias" not in wb.sheetnames  # el PDF sí se encontró


def test_excel_abierto(entorno):
    copiar("cfdi40_ingreso.xml", entorno["carpeta"])
    cfg = cargar_config(entorno["config"])
    entorno["excel"].parent.mkdir(parents=True)
    bloqueo = entorno["excel"].with_name("~$" + entorno["excel"].name)
    bloqueo.write_bytes(b"lock")
    with pytest.raises(ExcelBloqueadoError, match="ABIERTO"):
        ejecutar(cfg)
    assert main(["--config", str(entorno["config"]), "--no-abrir"]) == 3
    bloqueo.unlink()
    assert main(["--config", str(entorno["config"]), "--no-abrir"]) == 0
    assert list((entorno["raiz"] / "logs").glob("facturas_*.log"))


def test_uuid_en_columna_oculta_y_control(entorno):
    copiar("cfdi40_ingreso.xml", entorno["carpeta"])
    ejecutar(cargar_config(entorno["config"]))
    wb = load_workbook(entorno["excel"])
    assert wb["NOV"].cell(2, COL_UUID).value == "11111111-1111-4111-8111-111111111111"
    assert wb["_control"]["A2"].value == "11111111-1111-4111-8111-111111111111"


def test_config_rfc_invalido(entorno, capsys):
    texto = entorno["config"].read_text(encoding="utf-8").replace("LONE800101AB1", "CAMBIAME")
    entorno["config"].write_text(texto, encoding="utf-8")
    assert main(["--config", str(entorno["config"])]) == 2
    assert "RFC" in capsys.readouterr().out


def test_abre_todos_los_excel_modificados(entorno, monkeypatch):
    import cfdi_excel.main as m
    copiar("cfdi40_ingreso.xml", entorno["carpeta"])
    copiar("cfdi33_emitida_retenciones.xml", entorno["carpeta"])
    from conftest import ABRIR_EXCELS_REAL
    monkeypatch.setattr(m, "abrir_excels", ABRIR_EXCELS_REAL)
    llamadas = []
    monkeypatch.setattr(m.sys, "platform", "darwin")
    monkeypatch.setattr(m.subprocess, "run", lambda cmd, check=False: llamadas.append(cmd))
    assert m.main(["--config", str(entorno["config"])]) == 0
    assert llamadas == [["open", str(entorno["excel"]), str(entorno["excel_dic"])]]
    llamadas.clear()
    assert m.main(["--config", str(entorno["config"])]) == 0  # sin cambios: no abre nada
    assert llamadas == []


def test_carpeta_del_mes_preguntada_y_recordada(entorno, capsys):
    import cfdi_excel.main as m
    from cfdi_excel.config import cargar_config as cargar
    octubre = entorno["raiz"] / "Facturas OCT"
    copiar("cfdi40_ingreso.xml", entorno["carpeta"])          # carpeta anterior (NOV)
    copiar("cfdi33_emitida_retenciones.xml", octubre)        # carpeta nueva del mes
    arrastrada = str(octubre).replace(" ", "\\ ") + " "

    respuestas = iter([arrastrada])
    assert m.main(["--config", str(entorno["config"]), "--no-abrir", "--preguntar-carpeta"],
                  entrada=lambda _p: next(respuestas)) == 0
    assert "1 XML encontrados" in capsys.readouterr().out
    assert cargar(entorno["config"]).carpeta_facturas == octubre       # se recuerda
    assert entorno["excel_dic"].exists() and not entorno["excel"].exists()  # solo se procesó la carpeta elegida

    respuestas = iter([""])  # Enter = misma carpeta
    assert m.main(["--config", str(entorno["config"]), "--no-abrir", "--preguntar-carpeta"],
                  entrada=lambda _p: next(respuestas)) == 0
    assert "Última usada: " + str(octubre) in capsys.readouterr().out


def test_carpeta_por_argumento(entorno):
    import cfdi_excel.main as m
    copiar("cfdi40_ingreso.xml", entorno["carpeta"])
    assert m.main(["--config", str(entorno["config"]), "--no-abrir", "--carpeta", "/no/existe"]) == 2
    assert m.main(["--config", str(entorno["config"]), "--no-abrir", "--carpeta", str(entorno["carpeta"])]) == 0
    assert entorno["excel"].exists()
    assert cargar_config(entorno["config"]).carpeta_facturas == entorno["carpeta"]


def test_cancelar_pregunta(entorno):
    import cfdi_excel.main as m

    def ctrl_c(_p):
        raise KeyboardInterrupt
    assert m.main(["--config", str(entorno["config"]), "--preguntar-carpeta"], entrada=ctrl_c) == 130


def test_zip_del_sat_de_punta_a_punta(entorno):
    import zipfile
    with zipfile.ZipFile(entorno["carpeta"] / "SAT.zip", "w") as zf:
        for nombre in ("cfdi40_ingreso.xml", "cfdi33_emitida_retenciones.xml"):
            zf.write(Path(__file__).parent / "fixtures" / nombre, nombre)
    (entorno["carpeta"] / "roto.zip").write_bytes(b"x")
    r = ejecutar(cargar_config(entorno["config"]))
    assert (r.encontradas, r.nuevas, r.ya_registradas, r.errores) == (2, 2, 0, 1)
    assert entorno["excel"].exists() and entorno["excel_dic"].exists()
    assert ejecutar(cargar_config(entorno["config"])).nuevas == 0  # segunda vez: nada nuevo
    from openpyxl import load_workbook
    tipos = [f[1] for f in load_workbook(entorno["excel"])["Advertencias"].iter_rows(min_row=2, values_only=True)]
    assert "PDF faltante" not in tipos  # el ZIP del SAT no trae PDF: no se avisa
