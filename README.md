# cfdi-to-excel

Herramienta de línea de comandos (Python 3.9+, macOS) que lee facturas CFDI 3.3/4.0 en XML
y genera o actualiza un Excel de registro con el mismo formato que `excel-example-registro-gastos.xlsx`.
La guía para la persona usuaria está en [GUIA_USUARIO.md](GUIA_USUARIO.md).

## Arquitectura

```
src/cfdi_excel/
├─ config.py        lee y valida config.ini (rutas con ~, espacios, acentos; RFC; carpeta origen/destino; nombre mensual con {anio} {mes} {mes_nombre})
├─ scanner.py       búsqueda recursiva de XML/PDF, ignora basura de macOS, empareja nombres NFC + casefold
├─ parser.py        CFDI → Factura (ElementTree, Decimal); contraparte según RFC propio
├─ excel_writer.py  LibroRegistro: un libro por mes, inserción ordenada, UUID oculto, Advertencias, respaldo
├─ setup.py         asistente de `make setup` (escribe config.ini desde la plantilla)
├─ periodos.py      meses/bimestres y marcadores de nombre
└─ main.py          orquestación, logging, resumen y códigos de salida
```

Flujo: `escanear` → `parse_cfdi` → `asignar_contraparte` → agrupar por Excel destino →
verificar que **ningún** Excel esté abierto → insertar filas nuevas → advertencias → respaldo → guardado atómico.

### Reglas de negocio

| Tema | Decisión |
|---|---|
| Columnas | `Fecha, Razon Social, RFC, Concepto, Subtotal, IVA, TOTAL` (como el ejemplo). Columna **H = UUID oculta**. |
| Formatos | Fecha `d-mmm-yy`, importes contables con etiqueta `"MXN"` (mismo formato contable del ejemplo, que usaba "PLN"). Ambos configurables en `[formato]`. |
| Carpetas | `carpeta_facturas` = **origen** (XML/PDF, recursivo); `ejecutar.command` la **pregunta en cada corrida** (`--preguntar-carpeta`, Enter = última usada, se guarda en config.ini). `make ejecutar CARPETA=...` / `--carpeta` la fija sin preguntar. `carpeta_excel` = **destino** fijo de los Excel (p. ej. `…/SAT Lalo/2026/Gastos_Facturados`). |
| Excel | **Uno por mes** según la fecha de emisión: `Registro de gastos 2026-11 NOV.xlsx` (`nombre_excel`). Si en una corrida hay facturas de 2 meses se crean/actualizan 2 libros. |
| Apertura | Al terminar se abren **a la vez** todos los Excel creados o modificados (`abrir_excel_al_terminar`). Si no hubo cambios no se abre ninguno. |
| Hoja | `hoja = auto` → abreviatura del mes (`NOV`). |
| Concepto | Nombre del XML sin extensión y sin el sufijo ` XML` (`Diurex Emplaye NOV XML.xml` → `Diurex Emplaye NOV`). |
| Contraparte | RFC propio = Emisor → Receptor; = Receptor → Emisor; ninguno → Emisor + advertencia. |
| IVA | Suma de `Impuestos/Traslados/Traslado[@Impuesto="002"]/@Importe` **a nivel comprobante**. Exento/sin impuestos = 0. IEPS y retenciones no cuentan. |
| Tipo I | Normal. |
| Tipo E | Se registra con Subtotal/IVA/Total **negativos** + advertencia "Nota de crédito". |
| Tipo P / T | **Se omiten** (no son gasto/ingreso; el P duplicaría la factura PPD) y se anotan en Advertencias. |
| Tipo N | Se registra como ingreso con advertencia. |
| Moneda ≠ MXN | Importes originales sin convertir + advertencia con moneda y TipoCambio (no se añaden columnas para no romper el formato). |
| Sin timbre | Clave `SIN-UUID-<sha256>` del archivo + advertencia. |
| Duplicados | UUID ya presente en `_control` o en la columna H de cualquier hoja → no se agrega. |
| Trabajo manual | Nunca se reescriben filas existentes. Las nuevas se **insertan** en su posición por fecha; columnas extra (I, J…) viajan con su fila. |

Limitaciones conocidas de `openpyxl` al reescribir el libro: las fórmulas no se ajustan al insertar filas
(usar `=SUMA(E:E)` en vez de rangos fijos), y gráficos/imágenes insertados en el Excel se pierden.

### Códigos de salida
`0` ok · `1` error inesperado · `2` configuración o carpeta · `3` Excel abierto · `4` Excel ilegible.

## Desarrollo

```bash
make setup        # venv + asistente (carpeta de facturas, carpeta de Excel, RFC) → config.ini
make setup CARPETA="~/Dropbox/SAT Lalo/2026/Facturas NOV - DIC" CARPETA_EXCEL="~/Dropbox/SAT Lalo/2026/Gastos_Facturados" RFC=LONE871117J96 PROCESAR=no
make instalar     # venv/ + requirements.txt + requirements-dev.txt
make test         # pytest
make ejecutar     # procesa con config.ini (sin abrir Excel)
make nueva-version V=X.Y.Z   # sube VERSION y crea la sección del CHANGELOG
make verificar    # pruebas + comprobaciones de versión para el PR
make limpiar
```

`scripts/comun.sh` contiene la lógica común (búsqueda de Python 3.9+ priorizando Homebrew/python.org,
creación del venv, reinstalación de dependencias solo si cambia el hash de los requirements).

Las pruebas (`tests/`) usan XML anonimizados en `tests/fixtures/`: 4.0, 3.3 con retenciones, egreso,
sin IVA (exento y tasa 0), USD con IEPS, pago, malformado y no-CFDI. Los nombres NFD se crean en tiempo de prueba.
`test_formato_identico_al_ejemplo` compara celda a celda contra el Excel de ejemplo.

## Publicar una versión (flujo con rama y PR)

> Si el cambio lo hace un agente de IA, debe seguir [`AGENTS/`](AGENTS/README.md); es este mismo flujo con más detalle.

### 1. En tu computadora
```bash
git switch main && git pull --ff-only
git switch -c feat/mi-cambio              # feat/ fix/ docs/ chore/
git config core.fileMode true             # solo en tu copia de desarrollo (setup lo pone en false)

# … código + pruebas en tests/ …
make test

make nueva-version V=1.4.0                # sube VERSION y crea la sección en CHANGELOG.md
# edita CHANGELOG.md: reemplaza el TODO con lo que verá la persona usuaria
# actualiza GUIA_USUARIO.md / config.example.ini si aplica
make verificar                            # pruebas + VERSION mayor que main + CHANGELOG sin TODO + .command ejecutables

git add -A && git commit -m "Versión 1.4.0: descripción"
git push -u origin feat/mi-cambio
gh pr create --fill                       # usa .github/pull_request_template.md
```

### 2. En GitHub
- El workflow **Pruebas** (`.github/workflows/pruebas.yml`) corre en cada PR:
  - `make test` en **macOS (Python 3.12)** y en **Python 3.9** (versión mínima).
  - `scripts/verificar_version.sh`: falla si cambió código y `VERSION` no subió, si el CHANGELOG tiene `TODO`
    o si un `.command` perdió el permiso de ejecución.
- Haz merge cuando todo esté en verde (Squash o Merge commit).
- Recomendado: *Settings → Branches → Add rule* para `main`: **Require a pull request** y
  **Require status checks to pass** (marca los checks de *Pruebas*). Así nadie publica sin pruebas.

### 3. Después del merge
```bash
git switch main && git pull --ff-only
git tag -a v$(cat VERSION) -m "Versión $(cat VERSION)" && git push --tags
```

### 4. En la Mac de la persona usuaria
Doble clic en **`actualizar.command`**. Hace `git fetch` + `git merge --ff-only origin/main`, muestra
`Actualizado: 1.3.0 → 1.4.0` y las novedades (primera sección del CHANGELOG), y reinstala dependencias solo si
cambió `requirements.txt`. No toca `config.ini`, facturas, Excel, `backups/` ni `logs/`.

### Reglas para que la actualización nunca falle

| Regla | Por qué |
|---|---|
| **Nunca `git push --force` a `main`.** | La persona usuaria solo avanza (`--ff-only`); si se reescribe el historial, su actualización se detiene con "historial distinto". |
| **Todo merge a `main` es una publicación.** | `actualizar.command` descarga lo último de `main`, no la última etiqueta. Por eso cada PR sube `VERSION`. |
| **Opciones nuevas de `config.ini` con valor por defecto.** | Su `config.ini` no se actualiza con `git pull`. |
| **`.command` nuevos con `git update-index --chmod=+x`.** | Si no, no abren con doble clic (`actualizar.command` hace `chmod +x` como respaldo). |
| **Dependencias fijadas (`==`) y compatibles con Python 3.9.** | Se instalan solas en su `venv/` al detectar el cambio. |
| **Para revertir, publica una versión nueva con `git revert`.** | Ver `AGENTS/04-publicar-y-verificar.md`. |

Scripts para la persona usuaria: `instalar.command`, `ejecutar.command`, `configurar.command` (asistente de
`make setup` con doble clic) y `actualizar.command`.

## Instalación en la Mac remota (copiar y pegar en Terminal)

```bash
# 1) Herramientas de Apple (incluyen git y make). Acepta la ventana y espera a que termine.
xcode-select --install

# 2) Homebrew (pedirá la contraseña de la Mac)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
# Solo Apple Silicon (M1/M2/M3/M4):
if [ "$(uname -m)" = "arm64" ]; then
  echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
  eval "$(/opt/homebrew/bin/brew shellenv)"
fi

# 3) Python
brew install python

# 4) Descargar la herramienta
git clone https://github.com/trve-elopeznu/cfdi-to-excel.git ~/Documents/herramienta-facturas
cd ~/Documents/herramienta-facturas

# 5) Instalar entorno, pruebas y configuración guiada
#    (pregunta la carpeta de facturas, el RFC y dónde guardar el Excel)
./instalar.command          # o bien: make setup
```

### Repositorio privado

**Opción A, token (la más simple):**
1. En GitHub: foto de perfil → *Settings* → *Developer settings* → *Personal access tokens* →
   *Fine-grained tokens* → *Generate new token*.
2. *Repository access*: solo `cfdi-to-excel`; *Permissions* → *Contents*: **Read-only**. Fecha de expiración: 1 año.
3. Copia el token. En el `git clone`, cuando pida *Username* escribe tu usuario y en *Password* pega el token.
   macOS lo guarda en el Llavero (`osxkeychain`), así `actualizar.command` no lo vuelve a pedir.

**Opción B, llave SSH:**
```bash
ssh-keygen -t ed25519 -C "mac-facturas" -f ~/.ssh/id_ed25519 -N ""
pbcopy < ~/.ssh/id_ed25519.pub     # copia la llave pública
```
En GitHub → repositorio → *Settings* → *Deploy keys* → *Add deploy key* (solo lectura), pega y guarda.
Clona con `git clone git@github.com:trve-elopeznu/cfdi-to-excel.git ~/Documents/herramienta-facturas`.

### Permiso de ejecución
Los `.command` están versionados con `+x`. Si al clonar no abren:
```bash
cd ~/Documents/herramienta-facturas && chmod +x *.command scripts/*.sh
```
