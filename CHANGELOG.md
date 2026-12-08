# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [SemVer](https://semver.org/lang/es/).

## [1.1.0] - 2026-12-08
### Añadido
- `make setup`: asistente que instala el entorno, pregunta la carpeta de facturas (se puede arrastrar desde Finder), el RFC y la ruta del Excel, crea `config.ini` conservando los comentarios y ofrece procesar las facturas.
- `instalar.command` y `ejecutar.command` (si falta `config.ini`) usan el mismo asistente.

## [1.0.0] - 2026-12-08
### Añadido
- Importes en formato contable con etiqueta "MXN".
- Lectura de CFDI 3.3 y 4.0 (XML) y registro en Excel con el formato del ejemplo (`NOV-DIC`, columnas Fecha…TOTAL).
- Una hoja por bimestre (ENE-FEB … NOV-DIC) y un Excel por año (`{anio}`) o por bimestre (`{bimestre}`).
- Modo incremental por UUID (columna H oculta + hoja oculta `_control`); orden por fecha ascendente.
- Hoja `Advertencias`: XML inválidos, PDF faltante o sin XML, moneda extranjera, notas de crédito, pagos omitidos, RFC que no coincide.
- Respaldo automático en `backups/`, detección de Excel abierto (`~$archivo.xlsx`), logs diarios en `logs/`.
- Emparejamiento XML/PDF tolerante a NFD/NFC, mayúsculas y a la convención `Nombre XML.xml` + `Nombre.pdf`.
- Scripts `instalar.command`, `ejecutar.command`, `actualizar.command` y `Makefile`.
