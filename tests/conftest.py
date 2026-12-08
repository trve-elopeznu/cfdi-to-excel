from __future__ import annotations

import shutil
import textwrap
from pathlib import Path

import pytest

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


@pytest.fixture
def entorno(tmp_path: Path):
    """Carpeta de facturas + config.ini temporales."""
    carpeta = tmp_path / "Mis Facturas" / "Facturas NOV - DIC"
    carpeta.mkdir(parents=True)
    config = tmp_path / "config.ini"
    config.write_text(textwrap.dedent(f"""\
        [general]
        carpeta_facturas = {tmp_path / 'Mis Facturas'}
        archivo_excel = registros/Registro de gastos {{anio}}.xlsx
        rfc_propio = {RFC_PROPIO}
        hoja = auto

        [formato]
        etiqueta_moneda = MXN
        formato_fecha = d-mmm-yy

        [opciones]
        abrir_excel_al_terminar = no
        carpeta_backups = backups
        carpeta_logs = logs
        """), encoding="utf-8")
    return {"raiz": tmp_path, "carpeta": carpeta, "config": config,
            "excel": tmp_path / "registros" / "Registro de gastos 2026.xlsx"}
