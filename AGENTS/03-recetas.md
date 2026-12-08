# 03 — Recetas para cambios típicos

Cada receta indica los archivos a tocar y la prueba mínima. Después de cualquiera, sigue los pasos 5–8 de
`02-flujo-de-cambio.md`.

## A. Agregar una opción a `config.ini`
1. `src/cfdi_excel/config.py`: agrega el campo al `dataclass Config` y léelo en `cargar_config()` **con valor por defecto**.
   Valídalo y lanza `ConfigError` con un mensaje en español si es inválido.
2. `config.example.ini`: agrega la clave con un comentario que explique qué hace y un ejemplo.
3. Opcional: preguntarla en `src/cfdi_excel/setup.py`. `escribir_config()` solo reemplaza claves que existan en la plantilla.
4. Pruebas: un `config.ini` **sin** la clave nueva debe seguir funcionando (compatibilidad), y otro con la clave produce el efecto esperado.

## B. Cambiar o agregar una columna del Excel
> Rompe el "formato idéntico al ejemplo": confírmalo con la persona responsable. Probablemente sea **MAJOR**.
1. `excel_writer.py`: `ENCABEZADOS`, `ANCHOS`, `_estilos_fila()` y `agregar()`. **Mueve `COL_UUID`** si la columna H deja de estar libre,
   y considera que los Excel existentes tienen el UUID en H: `_leer_uuids()` debe seguir leyéndolo.
2. `main.py`: rellena el nuevo dato en `FilaRegistro`.
3. `tests/test_excel.py`: ajusta `test_formato_identico_al_ejemplo` y agrega una prueba de compatibilidad con un Excel creado por la versión anterior.

## C. Manejar un nuevo caso de CFDI (tipo, complemento, impuesto)
1. Crea el XML anonimizado en `tests/fixtures/`.
2. `parser.py`: extrae el dato (siempre `Decimal`, namespace según la versión). No asumas que un nodo existe.
3. `main.py`: decide si se registra, se omite o genera una advertencia (`_avisos_de_factura` / `TIPOS_OMITIDOS`).
4. Documenta la regla en `README.md` (tabla de reglas), en `AGENTS/01-contexto.md` (decisiones vigentes) y, si genera
   una advertencia nueva, en la tabla de `GUIA_USUARIO.md`.

## D. Agregar una advertencia nueva
1. `main.py`: `Aviso("Tipo corto", rel, uuid, "Detalle con la acción a tomar", destino)`.
   Las advertencias se deduplican por (tipo, archivo, detalle): no pongas fechas ni contadores en el detalle.
2. `GUIA_USUARIO.md`: agrega una fila en "Qué corregir según la hoja Advertencias" y en "Qué significan los mensajes".

## E. Agregar o modificar un script `.command`
1. Plantilla mínima:
   ```bash
   #!/bin/bash
   cd "$(dirname "$0")" || exit 1
   source scripts/comun.sh
   titulo "…"
   preparar_entorno requirements.txt || { pausar; exit 1; }
   # …
   pausar
   ```
2. `chmod +x nuevo.command && git add nuevo.command && git update-index --chmod=+x nuevo.command`
3. `bash -n nuevo.command` para revisar la sintaxis.
4. Documéntalo en `GUIA_USUARIO.md` y `README.md`. `make verificar` comprueba el permiso.

## F. Agregar o actualizar una dependencia
1. Versión exacta en `requirements.txt` (`paquete==X.Y.Z`), incluidas sus dependencias directas si las fijas.
   Las herramientas de prueba van en `requirements-dev.txt`.
2. Debe soportar **Python 3.9** y macOS arm64/x86_64.
3. No hace falta nada más: `scripts/comun.sh` detecta el cambio del hash y reinstala al ejecutar o actualizar.
4. Menciónala en el CHANGELOG ("la primera ejecución después de actualizar tarda un poco más").

## G. Corregir un bug reportado
1. Pide o lee el log (`logs/facturas_AAAA-MM-DD.log`) y, si hace falta, el XML **anonimizado** que falla.
2. Reprodúcelo con una prueba que falle.
3. Corrige y comprueba que la prueba pasa; versión **PATCH**.

## H. Cambiar mensajes o textos de la interfaz
- Mantén el español simple y la acción concreta ("Cierra el Excel y vuelve a ejecutar…").
- Si alguna prueba busca el texto (`grep "ABIERTO" tests/`), actualízala.
- Si el texto aparece en la guía, actualízala también.
