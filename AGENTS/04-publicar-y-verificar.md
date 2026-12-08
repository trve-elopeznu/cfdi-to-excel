# 04 — Publicar y verificar la entrega

## 1. Etiquetar la versión (después del merge)
```bash
git switch main
git pull --ff-only
cat VERSION                              # p. ej. 1.4.0
git tag -a v$(cat VERSION) -m "Versión $(cat VERSION)"
git push --tags
```
Opcional: `gh release create v$(cat VERSION) --notes-from-tag` o con las notas del CHANGELOG.

## 2. Simular la actualización de la persona usuaria
Comprueba que una instalación **anterior** se actualiza bien, sin tocar la instalación real:
```bash
tmp="$(mktemp -d)"
git clone -q git@github.com:trve-elopeznu/cfdi-to-excel.git "$tmp/h"
cd "$tmp/h"
git reset -q --hard v<VERSION_ANTERIOR>   # simula una Mac con la versión anterior
git branch -u origin/main
printf '\n' | ./actualizar.command        # debe mostrar "Actualizado: anterior → nueva"
ls -l *.command                           # deben tener permiso de ejecución (-rwxr-xr-x)
make test
cd - && rm -rf "$tmp"
```
**Criterio de salida:** muestra `✅ Actualizado: X → Y`, las novedades del CHANGELOG y las pruebas pasan.

## 3. Avisar a la persona usuaria
Mensaje sugerido (ajústalo con el CHANGELOG):
> Hay una versión nueva de la herramienta de facturas (X.Y.Z). Haz doble clic en **actualizar.command** y presiona Enter
> al terminar. Novedades: …

Si la versión exige una acción adicional (MAJOR), explica los pasos exactos y actualiza `GUIA_USUARIO.md`.

## 4. Revertir si algo salió mal
**Nunca** reescribas `main`. Publica una versión nueva que deshaga el cambio:
```bash
git switch main && git pull --ff-only
git switch -c fix/revertir-X.Y.Z
git revert <commit_del_merge>             # en un merge commit: git revert -m 1 <commit>
make nueva-version V=X.Y.(Z+1)            # CHANGELOG: "Corregido: se revirtió …"
make verificar
# PR → merge → etiqueta, igual que siempre
```
Emergencia en la Mac de la persona usuaria (lo hace soporte por Terminal):
```bash
cd ~/Documents/herramienta-facturas
git checkout vX.Y.Z      # versión anterior estable
# Para volver a recibir actualizaciones cuando esté corregido:
git checkout main
```
Los Excel modificados por una versión defectuosa se recuperan desde `backups/`.
