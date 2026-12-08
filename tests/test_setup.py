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
    arrastrada = str(tmp_path / "Mis Facturas").replace(" ", "\\ ") + " "
    entrada = respuestas(
        "/no/existe", "n",       # carpeta inválida, no crearla
        arrastrada,              # carpeta arrastrada desde Finder
        "malo", "lone871117j96", # RFC inválido y luego válido
        "",                      # Excel: aceptar valor por defecto
        "n",                     # no procesar todavía
    )
    assert main(["--config", str(config)], entrada=entrada) == 0

    cfg = cargar_config(config)
    assert cfg.carpeta_facturas == tmp_path / "Mis Facturas"
    assert cfg.rfc_propio == "LONE871117J96"
    assert cfg.archivo_excel == str(tmp_path / "Mis Facturas" / "Registro de gastos {anio}.xlsx")
    texto = config.read_text(encoding="utf-8")
    assert "; Tu RFC" in texto and "etiqueta_moneda = MXN" in texto  # conserva comentarios y formato

    # Segunda vez: Enter conserva todo y procesa
    assert main(["--config", str(config), "--procesar", "si"], entrada=respuestas("", "", "")) == 0
    assert (tmp_path / "Mis Facturas" / "Registro de gastos 2026.xlsx").exists()


def test_setup_no_interactivo(tmp_path):
    carpeta = tmp_path / "Facturas"
    carpeta.mkdir()
    config = tmp_path / "config.ini"
    codigo = main(["--config", str(config), "--carpeta", str(carpeta), "--rfc", "LONE871117J96",
                   "--excel", str(tmp_path / "salida.xlsx"), "--procesar", "no"],
                  entrada=lambda _m: (_ for _ in ()).throw(AssertionError("no debe preguntar")))
    assert codigo == 0
    assert cargar_config(config).archivo_excel.endswith("salida.xlsx")
    assert main(["--config", str(config), "--carpeta", "/no/existe", "--rfc", "LONE871117J96",
                 "--excel", "x.xlsx", "--procesar", "no"]) == 2
    assert Path(config).exists()
