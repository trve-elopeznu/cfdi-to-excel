from datetime import datetime
from pathlib import Path

from cfdi_excel.config import cargar_config
from cfdi_excel.setup import limpiar_ruta, main
from conftest import copiar


def respuestas(*valores):
    it = iter(valores)
    return lambda _mensaje: next(it)


def test_limpiar_ruta_arrastrada_desde_finder():
    assert limpiar_ruta("/Users/ana/Mis\\ Facturas\\ NOV\\ -\\ DIC ") == "/Users/ana/Mis Facturas NOV - DIC"
    assert limpiar_ruta("'/Users/ana/Mis Facturas'") == "/Users/ana/Mis Facturas"
    assert limpiar_ruta("~/Documents/Facturas") == "~/Documents/Facturas"


def test_setup_interactivo_crea_config_y_procesa(tmp_path):
    carpeta = tmp_path / "Mis Facturas" / "NOV-DIC"
    copiar("cfdi40_ingreso.xml", carpeta)
    config = tmp_path / "config.ini"
    destino = tmp_path / "Dropbox" / "Gastos_Facturados"
    arrastrada = str(tmp_path / "Mis Facturas").replace(" ", "\\ ") + " "
    entrada = respuestas(
        "/no/existe", "n",       # carpeta inválida, no crearla
        arrastrada,              # carpeta de facturas arrastrada desde Finder
        str(destino), "s",       # carpeta de Excel: no existe → crearla
        "malo", "lone871117j96", # RFC inválido y luego válido
        "n",                     # no procesar todavía
    )
    assert main(["--config", str(config)], entrada=entrada) == 0

    cfg = cargar_config(config)
    assert cfg.carpeta_facturas == tmp_path / "Mis Facturas"
    assert cfg.rfc_propio == "LONE871117J96"
    assert cfg.nombre_excel == "Registro de gastos {anio}-{mes} {mes_nombre}.xlsx"
    assert cfg.carpeta_excel == destino
    assert cfg.ruta_excel(datetime(2026, 11, 3)) == destino / "Registro de gastos 2026-11 NOV.xlsx"
    texto = config.read_text(encoding="utf-8")
    assert "; Tu RFC" in texto and "etiqueta_moneda = MXN" in texto  # conserva comentarios y formato

    # Segunda vez: Enter conserva todo y procesa
    assert main(["--config", str(config), "--procesar", "si"], entrada=respuestas("", "", "")) == 0
    assert (destino / "Registro de gastos 2026-11 NOV.xlsx").exists()


def test_setup_no_interactivo(tmp_path):
    carpeta = tmp_path / "Facturas"
    carpeta.mkdir()
    config = tmp_path / "config.ini"
    codigo = main(["--config", str(config), "--carpeta", str(carpeta), "--rfc", "LONE871117J96",
                   "--carpeta-excel", str(tmp_path / "Destino"),
                   "--nombre-excel", "Gastos {mes_completo} {anio}", "--procesar", "no"],
                  entrada=lambda _m: (_ for _ in ()).throw(AssertionError("no debe preguntar")))
    assert codigo == 0
    assert cargar_config(config).ruta_excel(datetime(2026, 12, 1)) == tmp_path / "Destino" / "Gastos DICIEMBRE 2026.xlsx"
    assert main(["--config", str(config), "--carpeta", "/no/existe", "--rfc", "LONE871117J96",
                 "--procesar", "no"]) == 2
    assert Path(config).exists()


def test_config_antigua_con_archivo_excel_usa_su_carpeta(tmp_path):
    (tmp_path / "f").mkdir()
    config = tmp_path / "config.ini"
    config.write_text(
        f"[general]\ncarpeta_facturas = {tmp_path / 'f'}\n"
        f"archivo_excel = {tmp_path / 'Gastos Facturados' / 'Registro {anio}.xlsx'}\n"
        "rfc_propio = LONE871117J96\n", encoding="utf-8")
    cfg = cargar_config(config)
    assert cfg.carpeta_excel == tmp_path / "Gastos Facturados"
    assert cfg.ruta_excel(datetime(2026, 11, 1)).name == "Registro de gastos 2026-11 NOV.xlsx"
