# Guía de uso: Registro de facturas en Excel

## 1. ¿Qué hace?
Lee las facturas electrónicas (archivos **XML**) de una carpeta y las anota en un Excel, una fila por factura.
Si la vuelves a usar, solo agrega las facturas nuevas: no repite filas ni borra lo que escribiste a mano.

---

## 2. Primera vez (instalación)

Normalmente la deja instalada la persona de soporte. Si te toca a ti:

1. Abre **Terminal**: Finder → Aplicaciones → Utilidades → Terminal.
2. Copia y pega, uno por uno, los comandos de la sección *"Instalación en la Mac remota"* del archivo `README.md`
   (o los que te envíe soporte). Cuando pida la contraseña, escribe la de tu Mac: **no se ve al escribir, es normal**.
3. Al final la herramienta te hace **3 preguntas**:
   1. **Carpeta de facturas (origen):** donde están los XML y PDF, por ejemplo `Facturas NOV - DIC`.
      Arrastra la carpeta desde Finder a la ventana de Terminal y presiona **Enter**.
   2. **Carpeta de los Excel (destino):** siempre la misma, por ejemplo
      `Dropbox/DPS/SAT Lalo/2026/Gastos_Facturados`. También puedes arrastrarla.
   3. **Tu RFC.**
   Después pregunta si quieres procesar las facturas en ese momento.

La carpeta de facturas se elige **cada vez** que procesas (ver sección 3). Solo para cambiar la carpeta de los Excel
(por ejemplo al empezar un año) o el RFC, haz **doble clic en `configurar.command`**; presiona **Enter** en cada
pregunta para conservar el valor actual.

### Editar `config.ini` a mano (opcional)
1. En Finder abre la carpeta **Documentos → herramienta-facturas**.
2. Clic derecho sobre **config.ini** → **Abrir con** → **TextEdit**.
3. Si ves negritas o reglas de texto, ve a **Formato → Convertir a texto normal**.
4. Cambia solo lo que está después del signo `=`:
   - `carpeta_facturas =` la carpeta donde guardas los XML y PDF.
   - `carpeta_excel =` la carpeta donde se guardan los Excel.
     Escribe las rutas con espacios normales, sin `\` ni comillas.
   - `rfc_propio =` tu RFC.
5. Guarda con **Cmd + S** y cierra.

Ejemplo:
```
carpeta_facturas = /Users/eduardo/Documents/Facturas
carpeta_excel = /Users/eduardo/Library/CloudStorage/Dropbox/DPS/SAT Lalo/2026/Gastos_Facturados
rfc_propio = LONE871117J96
```

---

## 3. Uso diario

1. Guarda el **XML** y el **PDF** de cada factura en una carpeta. **Tú eliges cómo organizarlas**: una carpeta por mes
   (`Facturas NOV`), por bimestre (`Facturas NOV - DIC`) o como prefieras.
   Dale el mismo nombre a los dos archivos. También se acepta `Nombre XML.xml` junto a `Nombre.pdf`.
2. Asegúrate de que el **Excel esté cerrado**.
3. En Finder, haz **doble clic en `ejecutar.command`**.
4. La ventana te pregunta **qué carpeta de facturas procesar**:
   ```
   ¿Qué carpeta de facturas quieres procesar?
      Última usada: /Users/…/SAT Lalo/2026/Facturas OCT
      • Presiona Enter para usar la misma, o
      • ARRASTRA aquí la carpeta del mes (desde Finder) y presiona Enter.
   ```
   - Si es la misma carpeta de la vez anterior, solo presiona **Enter**.
   - Si es otra carpeta (un mes nuevo), **arrástrala** desde Finder a la ventana negra y presiona **Enter**.
   - Te dice cuántos XML encontró (`✅ 45 XML encontrados (0 sin PDF)`) y empieza a procesar.
   - Si te equivocaste, presiona **Ctrl + C** para cancelar sin cambiar nada.
5. Al final verás algo como:
   ```
   RESUMEN: 2 facturas nuevas, 0 omitidas, 0 errores
   ```
6. Se abren a la vez los Excel que cambiaron (uno por mes). Revísalos, guárdalos y presiona **Enter** para cerrar la ventana negra.

Los Excel se guardan **siempre** en la misma carpeta (por ejemplo `Gastos_Facturados`), **uno por mes** según la fecha
de cada factura: `Registro de gastos 2026-11 NOV.xlsx`, `Registro de gastos 2026-12 DIC.xlsx`… Si la carpeta que
procesaste tiene facturas de dos meses, **se abren los dos Excel a la vez**. Cada Excel tiene la hoja del mes y una hoja
**Advertencias** con lo que conviene revisar. Puedes agregar notas o columnas a la derecha: la herramienta no las borra.

> **Atajo (opcional):** para tenerlo a mano, arrastra `ejecutar.command` al **Dock** (lado derecho, junto a la papelera),
> o haz clic derecho → **Crear alias** y mueve el alias al Escritorio.

---

## 4. Rutina de cada mes

Haz esto **cada mes**, por ejemplo en los primeros 5 días del mes siguiente, antes de enviar la información al contador.
También puedes procesar varias veces durante el mes: solo se agregan las facturas nuevas.

### Durante el mes
- Crea (en Finder) la carpeta donde guardarás las facturas del mes, por ejemplo
  `Dropbox/DPS/SAT Lalo/2026/Facturas NOV`.
- Cada vez que recibas una factura, descarga **los dos archivos** (XML y PDF) y guárdalos en esa carpeta.
- Usa el **mismo nombre** para los dos archivos: `Gas Auto 16 NOV.xml` y `Gas Auto 16 NOV.pdf`,
  o bien `Gas Auto 16 NOV XML.xml` y `Gas Auto 16 NOV.pdf`.
- Usa nombres que expliquen el gasto: ese nombre aparece en la columna **Concepto** del Excel.

### Al cerrar el mes (paso a paso)

1. **Revisa que estén todas las facturas del mes** en su carpeta: un XML y un PDF por cada compra.
2. **Cierra Excel** por completo (Excel → Salir).
3. Haz **doble clic en `ejecutar.command`**.
4. Cuando pregunte la carpeta, **arrastra la carpeta de facturas de ese mes** y presiona **Enter**
   (o solo **Enter** si es la misma de la vez anterior). Espera el **RESUMEN**.
5. Se abren los Excel del mes (o de dos meses, si la carpeta tenía facturas de ambos). En **cada** Excel revisa:
   - [ ] La hoja del mes (`NOV`, `DIC`…): que estén todas las facturas, con fecha, proveedor y montos correctos.
   - [ ] Las **notas de crédito** salen en **negativo** (entre paréntesis): es correcto.
   - [ ] La hoja **Advertencias**: corrige lo que aparezca (ver la tabla de abajo).
6. Si corregiste algo (un PDF faltante o un nombre mal escrito), **cierra los Excel** y vuelve a hacer doble clic en
   `ejecutar.command` con la **misma carpeta** (Enter). No se duplica nada: solo se agrega lo que faltaba.
7. Guarda los Excel (**Cmd + S**) y ciérralos. Ya puedes enviarlos o compartirlos.

> Procesar una carpeta que ya procesaste, o una carpeta con facturas de varios meses, **no duplica nada**:
> cada factura se reconoce por su folio fiscal (UUID) y va siempre al Excel de su mes.

### ¿Empezó un año nuevo?
Los Excel de cada año conviene guardarlos en su propia carpeta. Crea en Dropbox la carpeta del año,
por ejemplo `SAT Lalo/2027/Gastos_Facturados`, y luego haz **doble clic en `configurar.command`**:
- 1.ª pregunta (carpeta de facturas): arrastra la carpeta de facturas de enero, o presiona **Enter**.
- 2.ª pregunta (carpeta de los Excel): **arrastra la carpeta `Gastos_Facturados` nueva**.
- 3.ª pregunta (RFC): **Enter**.

### Qué corregir según la hoja Advertencias

| Advertencia | Qué hacer |
|---|---|
| **PDF faltante** | Descarga el PDF de esa factura y guárdalo con el mismo nombre que el XML. |
| **PDF sin XML** | Falta el XML o el nombre no coincide (por ejemplo `Pleuche` en lugar de `Peluche`). Descarga el XML o corrige el nombre. |
| **Error** (XML mal formado / no es un CFDI) | El XML está dañado: descárgalo de nuevo del portal del proveedor o del SAT. |
| **Nota de crédito** | Solo informa que se anotó en negativo. Confirma que sea una devolución o descuento. |
| **Moneda extranjera** | Está en dólares u otra moneda y no se convirtió. Si el contador lo pide, conviértelo a mano. |
| **RFC no coincide** | La factura no está a tu nombre. Pide al proveedor que la corrija. |
| **Omitida (Pago / Traslado)** | Es un complemento de pago: no es un gasto nuevo. No hay que hacer nada. |

> Las advertencias ya corregidas se quedan en la hoja como historial. Puedes borrar esas filas a mano si quieres.

### Qué NO hacer
- **No** cambies el nombre de los Excel ni los muevas de la carpeta `Gastos_Facturados`: la herramienta los busca ahí con ese nombre.
- **No** borres la columna oculta **H (UUID)** ni la hoja oculta `_control`: así la herramienta sabe qué facturas ya registró.
- **Si borras una fila** del Excel, esa factura **no** se vuelve a agregar sola. Si la borraste por error, recupérala de
  la carpeta `backups` o pide ayuda a soporte.
- **No** proceses con el Excel abierto: la herramienta te avisará y no hará cambios.

### Una vez al mes (recomendado)
- Haz doble clic en **`actualizar.command`** para tener la última versión.

---

## 5. Actualizar la herramienta

1. Doble clic en **`actualizar.command`**.
2. Verás algo como `Actualizado: 1.0.0 → 1.1.0`, o "Ya tienes la versión más reciente".
3. Presiona Enter para cerrar.

Tu `config.ini`, tus facturas y tus Excel **nunca** se modifican al actualizar.

---

## 6. Qué significan los mensajes

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| ✔ Nueva | La factura se agregó al Excel. | Nada. |
| Ya estaban registradas | Esas facturas ya estaban en el Excel. | Nada. |
| ⚠ Falta el PDF de… | Hay XML pero no un PDF con el mismo nombre. | Revisa que exista el PDF y que el nombre sea igual. |
| ⚠ PDF sin XML | Hay un PDF sin XML que le corresponda (¿nombre mal escrito?). | Corrige el nombre del PDF o del XML. |
| ✖ ERROR … XML mal formado / no es un CFDI | El archivo está dañado o no es una factura. | Descarga el XML otra vez. Las demás facturas sí se procesan. |
| Omitida (Pago / Traslado) | Es un complemento de pago o un traslado, no una compra. | Nada, se omite a propósito. |
| Nota de crédito | Es una devolución o descuento: se anota en negativo. | Revisa que corresponda. |
| Moneda extranjera | La factura está en dólares u otra moneda; se anotó sin convertir. | Convierte a mano si lo necesitas. |
| RFC no coincide | Tu RFC no aparece en la factura. | Verifica `rfc_propio` en config.ini o la factura. |
| Respaldo creado | Se guardó una copia del Excel anterior en la carpeta `backups`. | Nada. Sirve para recuperar información. |

---

## 7. Problemas frecuentes

**"El archivo de Excel parece estar ABIERTO"**
Cierra el Excel (Cmd + W o Excel → Salir) y vuelve a hacer doble clic en `ejecutar.command`.
Si ya está cerrado y el aviso sigue, borra el archivo que empieza con `~$` que indica el mensaje.
Para ver archivos ocultos en Finder presiona **Cmd + Shift + .** (punto).

**"No se puede abrir porque es de un desarrollador no identificado"** (Gatekeeper)
- Clic derecho sobre el `.command` → **Abrir** → **Abrir**. Solo hace falta la primera vez.
- O bien: **Ajustes del Sistema → Privacidad y seguridad**, baja hasta el mensaje del archivo y pulsa **Abrir de todos modos**.
- Si la carpeta se instaló con `git clone` esto casi nunca aparece. Ocurre sobre todo si se descargó como ZIP.

**"no tienes permiso" / el doble clic no hace nada**
En Terminal: `cd ~/Documents/herramienta-facturas && chmod +x *.command`

**"macOS no permite a Terminal leer la carpeta"**
macOS protege Documentos, Escritorio y Descargas. Ve a **Ajustes del Sistema → Privacidad y seguridad →
Archivos y carpetas** y activa la carpeta para **Terminal**. Si no aparece, usa **Acceso total al disco** →
botón **+** → Aplicaciones → Utilidades → Terminal. Cierra Terminal y vuelve a intentarlo.

**"No se encontró Python 3.9 o superior"**
Haz doble clic en `instalar.command`. Si sigue fallando, en Terminal: `brew install python`.

**"La carpeta de facturas no existe"**
Seguramente la carpeta se renombró o se movió. Vuelve a ejecutar `ejecutar.command` y **arrastra** la carpeta correcta cuando la pida.

**"El RFC … no es válido"**
Escribe tu RFC completo en `rfc_propio`, sin espacios.

**"No se pudo conectar con el repositorio"** (al actualizar)
Revisa tu internet. Si dice *Authentication*, avisa a soporte para renovar el acceso.

**Se borró algo del Excel por error**
En la carpeta `backups` hay copias con fecha y hora (`…_backup_AAAAMMDD_HHMM.xlsx`).

### ¿A quién contactar?
Soporte: **Eduardo López Núñez**. Cuando escribas, adjunta el archivo más reciente de la carpeta **`logs`**
y una foto de la ventana con el mensaje.
