# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [SemVer](https://semver.org/lang/es/).

## [1.7.0] - 2026-12-11
### Añadido
- **ZIP del SAT:** si en la carpeta de facturas hay un archivo `.zip`, se descomprime solo en esa misma carpeta
  y sus facturas se procesan. Ya no hace falta guardar las facturas una por una.
  Volver a procesar no duplica ni sobrescribe nada. Un ZIP dañado aparece en la hoja Advertencias.
  El ZIP del SAT no trae PDF, así que para esas facturas no se avisa "PDF faltante".

## [1.6.1] - 2026-12-11
### Corregido
- La instalación usa la dirección `https://` del repositorio (público): ya no pide cuenta de GitHub ni llave SSH.
  La 1.6.0 mostraba la dirección SSH y fallaba con "correct access rights".
- `GUIA_USUARIO.md` incluye los 3 pasos de instalación y qué hacer con ese error.

## [1.6.0] - 2026-12-11
### Cambiado
- Soporte para Mac **Intel (x86_64)** además de Apple Silicon.
- `instalar.command` ya no usa Homebrew: si falta Python, instala Python 3.13 oficial de python.org
  (funciona en Intel y Apple Silicon). Las instalaciones existentes siguen funcionando igual.
- Pruebas de GitHub también en una Mac Intel.

## [1.5.0] - 2026-12-09
### Cambiado
- Código y documentación simplificados (sin cambios en el uso diario).
- `config.ini` solo tiene 4 opciones: carpeta de facturas, carpeta de los Excel, nombre de los Excel y RFC.
  Formato de fecha, moneda "MXN", hoja por mes, `backups/` y `logs/` son fijos; las opciones antiguas se ignoran.
- Un XML sin Timbre Fiscal (UUID) ahora se reporta como error, porque no es una factura válida.
- `GUIA_USUARIO.md` reescrita como guía rápida de una página: 4 pasos por mes, tabla de advertencias y qué hacer si algo falla.
- Pruebas de GitHub solo en macOS (Python de Apple 3.9 y de Homebrew); el clonado ahora funciona con el repositorio SHA-256.
### Eliminado
- `make nueva-version`, `make config`, `make version` y `AGENTS/checklist-pr.md` (la checklist vive en la plantilla del PR).

## [1.4.0] - 2026-12-08
### Añadido
- Carpeta `AGENTS/` (y `AGENTS.md`) con el flujo y las reglas para hacer cambios mediante agentes de IA.
- Pruebas automáticas en GitHub (macOS y Python 3.9) y verificación de versión en cada PR; plantilla de PR.
- `make nueva-version V=X.Y.Z` y `make verificar`.
- README: flujo completo de rama → PR → merge → `actualizar.command`.

Para la persona usuaria no cambia nada en el uso diario.

## [1.3.0] - 2026-12-08
### Cambiado
- `ejecutar.command` **pregunta en cada ejecución la carpeta de facturas** a procesar (arrastrar desde Finder; Enter = la última usada, que se recuerda en `config.ini`). Las carpetas pueden ser mensuales, bimestrales o como prefiera el usuario.
- Nuevos parámetros `--carpeta` y `--preguntar-carpeta`; `make ejecutar CARPETA=...`.
- GUIA_USUARIO: uso diario y rutina mensual actualizados.

## [1.2.1] - 2026-12-08
### Añadido
- `configurar.command`: doble clic para cambiar la carpeta de facturas, la de los Excel o el RFC (mismo asistente que `make setup`).
- GUIA_USUARIO: sección **4. Rutina de cada mes** (checklist de cierre mensual, cambio de bimestre o de año, qué corregir según Advertencias y qué no hacer).

## [1.2.0] - 2026-12-08
### Cambiado
- **Un Excel por mes** (`Registro de gastos 2026-11 NOV.xlsx`, hoja `NOV`) en lugar de uno por año con hojas bimestrales.
- Nueva opción `carpeta_excel`: carpeta destino fija de los Excel (p. ej. `…/SAT Lalo/2026/Gastos_Facturados`), separada de `carpeta_facturas` (origen). `archivo_excel` se reemplaza por `nombre_excel`; los `config.ini` antiguos siguen funcionando (se usa la carpeta de `archivo_excel`).
- Al terminar se abren **todos** los Excel creados o modificados a la vez.
- `make setup` pregunta carpeta origen, carpeta destino y RFC (`CARPETA=`, `CARPETA_EXCEL=`, `RFC=`, `PROCESAR=`).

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
