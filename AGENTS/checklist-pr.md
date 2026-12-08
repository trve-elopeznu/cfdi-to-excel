# Checklist antes de pedir el merge

Copia esta lista en el PR y marca cada punto. Si alguno no aplica, escribe por qué.

## Código
- [ ] Respeta las 12 reglas de `01-contexto.md` (Decimal, Python 3.9, sin datos reales, compatibilidad de `config.ini`…).
- [ ] Mensajes nuevos en español simple, con la acción a tomar.
- [ ] Sin `print` de depuración ni código comentado sobrante.

## Pruebas
- [ ] Prueba nueva que cubre el cambio (y que fallaba antes, si es un bug).
- [ ] `make test` pasa en local.
- [ ] CI en verde: **Pruebas** (macOS + Python 3.9) y **VERSION, CHANGELOG y permisos**.

## Versión y documentación
- [ ] `make nueva-version V=X.Y.Z` con el tipo correcto (PATCH / MINOR / MAJOR).
- [ ] `CHANGELOG.md` sin `TODO`, escrito para la persona usuaria.
- [ ] `GUIA_USUARIO.md` actualizada si cambia algo visible.
- [ ] `README.md`, `AGENTS/01-contexto.md` y `config.example.ini` actualizados si cambian reglas u opciones.
- [ ] `make verificar` termina con ✅.

## Seguridad de la entrega
- [ ] `git status` / `git diff --cached --stat` revisados: sin `config.ini`, facturas, Excel con datos, `backups/` ni `logs/`.
- [ ] Ningún `push --force` a `main`.
- [ ] Si es MAJOR: pasos para la persona usuaria redactados y listos para enviarse.

## Después del merge
- [ ] Etiqueta `vX.Y.Z` publicada.
- [ ] Simulación de `actualizar.command` desde la versión anterior (ver `04-publicar-y-verificar.md`).
- [ ] Aviso enviado a la persona usuaria.
