# 01 — Contexto y reglas

## Qué es
CLI en Python 3.9+ que lee facturas CFDI 3.3/4.0 (XML) y registra cada una en un Excel mensual
(`Registro de gastos 2026-11 NOV.xlsx`) con el formato exacto de `excel-example-registro-gastos.xlsx`,
con la etiqueta "MXN" en lugar de "PLN" (formatos fijos en `excel_writer.py`).

## Quién la usa
Una persona **no técnica** con una **Mac**. Solo usa doble clic en:
- `ejecutar.command`: pregunta la carpeta de facturas, procesa y abre los Excel modificados.
- `configurar.command`: cambia la carpeta de los Excel o el RFC.
- `actualizar.command`: `git fetch` + `git merge --ff-only` + dependencias.
- `instalar.command`: solo la primera vez.

Todo mensaje que vea la persona usuaria debe estar **en español, en lenguaje simple y decir qué hacer**.

## Mapa del código

| Ruta | Responsabilidad |
|---|---|
| `src/cfdi_excel/config.py` | Lee y valida `config.ini`. `guardar_valor()` modifica una clave conservando comentarios. |
| `src/cfdi_excel/scanner.py` | Búsqueda recursiva de XML/PDF, ignora basura de macOS, empareja nombres (NFC + casefold + sufijo " XML"). |
| `src/cfdi_excel/parser.py` | CFDI → `Factura` con `Decimal`. IVA = traslados `002` a nivel comprobante. Contraparte según RFC. |
| `src/cfdi_excel/excel_writer.py` | `LibroRegistro`: estilos del ejemplo, inserción ordenada por fecha, UUID oculto (col. H), `_control`, `Advertencias`, respaldo y guardado atómico. |
| `src/cfdi_excel/main.py` | Orquestación, logging, elección de carpeta, resumen, apertura de los Excel, códigos de salida. |
| `src/cfdi_excel/setup.py` | Asistente de `make setup` / `configurar.command`. |
| `src/cfdi_excel/periodos.py` | Abreviaturas de mes y marcadores del nombre del Excel (`{anio} {mes} {mes_nombre}`). |
| `scripts/comun.sh` | Funciones bash compartidas: busca Python, crea `venv/`, reinstala dependencias si cambia su hash. |
| `scripts/verificar_version.sh` | Usado por `make verificar` y por el CI. |
| `tests/` | pytest. `conftest.py` crea un entorno temporal; `fixtures/` contiene XML anonimizados. |

## Reglas que NO se pueden romper

1. **Datos reales fuera de Git.** Nunca agregues facturas, Excel con datos, `config.ini`, `backups/` ni `logs/`.
   Los XML de prueba van anonimizados (RFC genéricos como `AAA010101AAA`; RFC propio de prueba `LONE800101AB1`).
2. **Montos con `Decimal`**, nunca `float`. Redondeo `ROUND_HALF_UP` a 2 decimales.
3. **Formato del Excel idéntico al ejemplo** (columnas, anchos, fuentes, bordes, formato contable, relleno amarillo en TOTAL).
   `tests/test_excel.py::test_formato_identico_al_ejemplo` lo protege. Si lo cambias a propósito, actualiza la prueba y documéntalo.
4. **Nunca sobrescribir trabajo manual.** Solo se insertan filas nuevas; no se editan ni reordenan las existentes.
   La deduplicación es por UUID (columna H oculta + hoja `_control`).
5. **Respaldo antes de modificar** un Excel existente y **no escribir si está abierto** (archivo `~$`).
6. **Un archivo malo no detiene el proceso.** Se registra en `Advertencias` y en el log, y se continúa.
7. **Compatibilidad hacia atrás de `config.ini`.** El `config.ini` de la persona usuaria no se actualiza con `git pull`.
   Toda opción nueva debe tener **valor por defecto** en `config.py`. Las opciones renombradas deben seguir leyéndose
   (ver `archivo_excel` → `carpeta_excel`/`nombre_excel`).
8. **Python 3.9** como mínimo: `from __future__ import annotations`, sin `match`, sin `X | Y` en tiempo de ejecución,
   sin `str.removeprefix` en rutas críticas.
9. **macOS, Intel (x86_64) y Apple Silicon (arm64).** Sin Homebrew (no tiene paquetes para Intel); Python sale de
   python.org (universal2) o de Apple (3.9). Nada de binarios o dependencias solo de una arquitectura.
   **macOS primero.** Rutas con espacios, acentos (NFD/NFC) y `~`. Usa `pathlib`. Los scripts `.command` empiezan con
   `cd "$(dirname "$0")"`, terminan con `pausar` y deben quedar **ejecutables en Git** (`100755`).
10. **Dependencias mínimas y fijadas** en `requirements.txt` (`==`). Las de pruebas van en `requirements-dev.txt`.
11. **`main` solo avanza.** Nada de `git push --force` ni reescribir historial en `main`: rompería `actualizar.command` (`--ff-only`).
12. **Todo lo que se mergea a `main` es una publicación.** Cada merge debe subir `VERSION` y tener su sección en `CHANGELOG.md`.

## Decisiones de negocio vigentes

| Tema | Regla |
|---|---|
| Tipo I | Se registra normal. |
| Tipo E | Importes en negativo + advertencia "Nota de crédito". |
| Tipo P / T | Se omiten + advertencia "Omitida". |
| Tipo N y otros | Se registran normal. |
| Sin timbre (UUID) | Error: no es una factura válida. |
| Moneda ≠ MXN | Importes originales sin convertir + advertencia. |
| RFC propio no coincide | Contraparte = emisor + advertencia. |
| ZIP en la carpeta | Se descomprime junto al ZIP (solo `.xml`/`.pdf`, solo el nombre del archivo, sin sobrescribir); el ZIP se conserva. |
| Concepto | Nombre del XML sin extensión y sin el sufijo " XML". |
| Hoja | Abreviatura del mes (`NOV`). Un Excel por mes en `carpeta_excel`. |

Si una petición contradice estas reglas, **pregunta a la persona responsable antes de implementarla**.
