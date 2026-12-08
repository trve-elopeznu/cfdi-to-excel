# 05 — Soporte a la persona usuaria

## Información que hay que pedir
1. Una captura de la ventana negra con el mensaje.
2. El log más reciente: `~/Documents/herramienta-facturas/logs/facturas_AAAA-MM-DD.log`.
3. La versión: archivo `VERSION`, o `make version`.
4. Si falla una factura concreta: el XML, **anonimizado** antes de agregarlo a `tests/fixtures/`.

> El log y los XML contienen RFC y nombres reales: **no los subas a Git** ni los pegues en issues públicos.

## Códigos de salida de `python -m cfdi_excel`

| Código | Significado | Acción |
|---|---|---|
| 0 | OK | — |
| 1 | Error inesperado (traza en el log) | Reproducir con prueba → **PATCH**. |
| 2 | Configuración inválida o carpeta inexistente o sin permisos | Revisar `config.ini` / `configurar.command`; permisos de Terminal (Privacidad y seguridad). |
| 3 | Excel abierto (`~$…` o sin permiso de escritura) | Cerrar Excel o borrar el `~$` huérfano. |
| 4 | Excel ilegible o corrupto | Restaurar desde `backups/`. |
| 130 | La persona usuaria canceló (Ctrl+C) | — |

## Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| Se registran de nuevo facturas ya existentes | Se renombró o movió el Excel, o se borró la columna H / la hoja `_control` | Restaurar el Excel desde `backups/`; no renombrar los Excel. |
| "PDF sin XML" / "PDF faltante" | Nombres distintos (errata) | Renombrar para que coincidan (`Nombre.pdf` ↔ `Nombre.xml` o `Nombre XML.xml`). |
| `actualizar.command`: "archivos del programa modificados" | Alguien editó código en la Mac | `git diff` para ver qué cambió; `git stash` y actualizar de nuevo. |
| `actualizar.command`: "historial distinto" | Se reescribió `main` (no debería pasar) | `git fetch && git reset --hard origin/main`, solo si `git status` no muestra trabajo valioso. |
| "No se encontró Python 3.9" | Homebrew o Python desinstalado o actualizado | `instalar.command` o `brew install python`. `venv/` se recrea solo. |
| Doble clic no hace nada | Perdió el permiso de ejecución | `chmod +x *.command scripts/*.sh` |

## Diagnóstico remoto rápido (Terminal en la Mac de la persona usuaria)
```bash
cd ~/Documents/herramienta-facturas
cat VERSION && git status -sb && git log --oneline -3
grep -E '^(carpeta_|nombre_excel|hoja|abrir)' config.ini
tail -50 "logs/$(ls -t logs | head -1)"
make test
```
