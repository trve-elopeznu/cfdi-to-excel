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

Cuando empieces un bimestre nuevo (otra carpeta de facturas) o un año nuevo, abre Terminal y escribe:
```
cd ~/Documents/herramienta-facturas && make setup
```
Presiona **Enter** en cada pregunta para conservar el valor actual.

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

1. Guarda el **XML** y el **PDF** de cada factura en tu carpeta de facturas.
   Por ejemplo, una carpeta por bimestre: `Facturas NOV - DIC`.
   Dale el mismo nombre a los dos archivos. También se acepta `Nombre XML.xml` junto a `Nombre.pdf`.
2. Asegúrate de que el **Excel esté cerrado**.
3. En Finder, haz **doble clic en `ejecutar.command`**.
4. Se abre una ventana negra con el avance. Al final verás algo como:
   ```
   RESUMEN: 2 facturas nuevas, 0 omitidas, 0 errores
   ```
5. Se abren a la vez los Excel que cambiaron (uno por mes). Revísalos, guárdalos y presiona **Enter** para cerrar la ventana negra.

Se crea **un Excel por mes** en la carpeta de los Excel, por ejemplo `Registro de gastos 2026-11 NOV.xlsx`
y `Registro de gastos 2026-12 DIC.xlsx`. Si procesaste facturas de dos meses, **se abren los dos Excel a la vez**:
revísalos y guárdalos (Cmd + S). Cada Excel tiene la hoja del mes y una hoja **Advertencias**
con lo que conviene revisar. Puedes agregar notas o columnas a la derecha: la herramienta no las borra.

> **Atajo (opcional):** para tenerlo a mano, arrastra `ejecutar.command` al **Dock** (lado derecho, junto a la papelera),
> o haz clic derecho → **Crear alias** y mueve el alias al Escritorio.

---

## 4. Actualizar la herramienta

1. Doble clic en **`actualizar.command`**.
2. Verás algo como `Actualizado: 1.0.0 → 1.1.0`, o "Ya tienes la versión más reciente".
3. Presiona Enter para cerrar.

Tu `config.ini`, tus facturas y tus Excel **nunca** se modifican al actualizar.

---

## 5. Qué significan los mensajes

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

## 6. Problemas frecuentes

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
Revisa `carpeta_facturas` en config.ini: sin comillas, con mayúsculas y acentos exactos.

**"El RFC … no es válido"**
Escribe tu RFC completo en `rfc_propio`, sin espacios.

**"No se pudo conectar con el repositorio"** (al actualizar)
Revisa tu internet. Si dice *Authentication*, avisa a soporte para renovar el acceso.

**Se borró algo del Excel por error**
En la carpeta `backups` hay copias con fecha y hora (`…_backup_AAAAMMDD_HHMM.xlsx`).

### ¿A quién contactar?
Soporte: **Eduardo López Núñez**. Cuando escribas, adjunta el archivo más reciente de la carpeta **`logs`**
y una foto de la ventana con el mensaje.
