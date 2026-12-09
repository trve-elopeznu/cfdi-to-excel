from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

import cfdi_excel.main

ABRIR_EXCELS_REAL = cfdi_excel.main.abrir_excels

FIXTURES = Path(__file__).parent / "fixtures"
RAIZ = Path(__file__).resolve().parents[1]
EXCEL_EJEMPLO = RAIZ / "excel-example-registro-gastos.xlsx"
RFC_PROPIO = "LONE800101AB1"


@pytest.fixture
def fixtures() -> Path:
    return FIXTURES


def copiar(nombre: str, destino: Path, nuevo_nombre: str = None, con_pdf: bool = True) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    xml = destino / (nuevo_nombre or nombre)
    shutil.copy(FIXTURES / nombre, xml)
    if con_pdf:
        xml.with_suffix(".pdf").write_bytes(b"%PDF-1.4\n")
    return xml


@pytest.fixture(autouse=True)
def no_abrir_excel(monkeypatch):
    """Las pruebas nunca abren Excel de verdad."""
    monkeypatch.setattr(cfdi_excel.main, "abrir_excels", lambda libros: None)


@pytest.fixture
def entorno(tmp_path: Path):
    """Carpeta de facturas + config.ini temporales."""
    carpeta = tmp_path / "Mis Facturas" / "Facturas NOV - DIC"
    carpeta.mkdir(parents=True)
    config = tmp_path / "config.ini"
    config.write_text(textwrap.dedent(f"""\
        [general]
        carpeta_facturas = {tmp_path / 'Mis Facturas'}
        carpeta_excel = {tmp_path / 'Dropbox' / 'SAT Lalo' / 'Gastos_Facturados'}
        nombre_excel = Registro de gastos {{anio}}-{{mes}} {{mes_nombre}}.xlsx
        rfc_propio = {RFC_PROPIO}
        """), encoding="utf-8")
    destino = tmp_path / "Dropbox" / "SAT Lalo" / "Gastos_Facturados"
    return {"raiz": tmp_path, "carpeta": carpeta, "config": config,
            "excel": destino / "Registro de gastos 2026-11 NOV.xlsx",
            "excel_dic": destino / "Registro de gastos 2026-12 DIC.xlsx"}
