# Guía rápida: facturas → Excel

La herramienta lee tus facturas (archivos **XML**) y las anota en un Excel, **un Excel por mes**.
Puedes usarla las veces que quieras: **nunca repite facturas** ni borra lo que escribiste en el Excel.

## Instalar (solo la primera vez)
Abre **Terminal** (Finder → Aplicaciones → Utilidades → Terminal), copia y pega estas líneas una por una y presiona **Enter**:
```
xcode-select --install
git clone https://github.com/trve-elopeznu/cfdi-to-excel.git ~/Documents/herramienta-facturas
~/Documents/herramienta-facturas/instalar.command
```
- La primera línea abre una ventana: pulsa **Instalar** y espera a que termine antes de seguir.
- No necesitas cuenta de GitHub. Si te pide contraseña, es la de tu Mac.

---

## Cada mes

**1. Guarda tus facturas**
Pon tus facturas en una carpeta del mes, por ejemplo `Facturas NOV`:
- **Lo más fácil:** deja ahí el **ZIP** que descargas del SAT. No hace falta descomprimirlo, la herramienta lo hace sola.
- O guarda el **XML** y el **PDF** de cada factura con el mismo nombre: `Gasolina 16 NOV.xml` y `Gasolina 16 NOV.pdf`.

**2. Cierra Excel**

**3. Doble clic en `ejecutar.command`**
Se abre una ventana negra que pregunta qué carpeta procesar:
- **Misma carpeta que la vez pasada:** presiona **Enter**.
- **Carpeta nueva:** **arrástrala** desde Finder a la ventana negra y presiona **Enter**.

**4. Revisa y guarda**
Se abren los Excel del mes. Revisa que estén todas las facturas, mira la hoja **Advertencias**
y guarda con **Cmd + S**. Presiona **Enter** para cerrar la ventana negra.

¿Corregiste algo? Repite desde el paso 2. Solo se agrega lo que faltaba.

---

## La hoja Advertencias

| Dice | Qué hacer |
|---|---|
| **PDF faltante** | Falta el PDF de una factura. Guárdalo con el mismo nombre que el XML. |
| **PDF sin XML** | Falta el XML o el nombre está mal escrito. Corrígelo. |
| **Error** | El XML o el ZIP está dañado. Descárgalo otra vez. |
| **Nota de crédito** | Es una devolución: aparece en negativo. Está bien. |
| **Moneda extranjera** | Está en dólares u otra moneda y no se convirtió a pesos. |
| **Omitida** | Es un comprobante de pago, no un gasto. Está bien. |
| **RFC no coincide** | La factura no está a tu nombre. Pide al proveedor que la corrija. |

---

## No hagas esto
- No cambies el nombre de los Excel ni los muevas de su carpeta.
- No borres filas del Excel. Si las borras, esas facturas no se vuelven a agregar solas.
- No uses la herramienta con el Excel abierto.

---

## Si algo falla

| Mensaje | Solución |
|---|---|
| "El Excel parece estar **ABIERTO**" | Cierra Excel y vuelve a intentar. |
| "No se puede abrir porque es de un desarrollador no identificado" | Clic derecho sobre el archivo → **Abrir** → **Abrir**. |
| "macOS no permite a Terminal leer la carpeta" | **Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas** → activa **Terminal**. |
| "Permission denied" o "correct access rights" al instalar | Copiaste una dirección que empieza con `git@`. Usa la de arriba, que empieza con `https://`. |
| "La carpeta de facturas no existe" | Vuelve a ejecutar y **arrastra** la carpeta correcta. |
| Otro problema | Avisa a soporte (abajo). |

**Actualizar la herramienta:** cuando soporte te avise, doble clic en `actualizar.command`.

**Año nuevo:** doble clic en `configurar.command` y arrastra la carpeta de Excel del año nuevo
(por ejemplo `SAT Lalo/2027/Gastos_Facturados`). En las demás preguntas presiona **Enter**.

**Soporte:** Eduardo López Núñez. Envía una foto de la ventana negra y el archivo más reciente de la carpeta **`logs`**.
