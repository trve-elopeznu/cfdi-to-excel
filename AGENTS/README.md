# AGENTS — Instrucciones para agentes de IA

Esta carpeta describe **qué tareas realizar y en qué orden** cuando un agente de IA (OpenCode, Claude Code, Copilot,
Codex, etc.) hace cambios en esta herramienta: desde recibir la petición hasta que la persona usuaria tiene
el cambio en su Mac con `actualizar.command`.

| Archivo | Cuándo leerlo |
|---|---|
| [01-contexto.md](01-contexto.md) | **Siempre, primero.** Qué es la herramienta, quién la usa, arquitectura y reglas que no se pueden romper. |
| [02-flujo-de-cambio.md](02-flujo-de-cambio.md) | Para cualquier cambio: rama → código → pruebas → versión → PR → merge → etiqueta. |
| [03-recetas.md](03-recetas.md) | Pasos concretos para cambios típicos (opción de config, columna, tipo de CFDI, `.command`, dependencia, bug). |
| [04-publicar-y-verificar.md](04-publicar-y-verificar.md) | Después del merge: etiqueta, comprobación de que la actualización llega a la persona usuaria y cómo revertir. |
| [05-soporte.md](05-soporte.md) | Cuando la persona usuaria reporta un problema: diagnóstico con logs y códigos de salida. |
| [`.github/pull_request_template.md`](../.github/pull_request_template.md) | Checklist que el PR debe cumplir antes del merge. |

## Resumen en 10 pasos

1. Leer `AGENTS/01-contexto.md` y el código afectado.
2. `git switch main && git pull && git switch -c tipo/descripcion-corta`
3. Escribir primero la prueba en `tests/` (con XML anonimizado en `tests/fixtures/` si hace falta).
4. Implementar el cambio respetando las reglas de `01-contexto.md`.
5. `make test` hasta que todo pase.
6. Subir `VERSION` y agregar arriba en `CHANGELOG.md` la sección `## [X.Y.Z] - fecha` escrita para la persona usuaria.
7. Actualizar `GUIA_USUARIO.md`, `README.md` y `config.example.ini` si aplica.
8. `make verificar` (pruebas + versión + CHANGELOG + permisos).
9. Commit, `git push -u origin <rama>`, `gh pr create` usando la plantilla. Esperar a que el CI esté en verde.
10. Tras el merge: `git switch main && git pull && git tag -a vX.Y.Z -m "Versión X.Y.Z" && git push --tags`.

La persona usuaria recibe el cambio con **doble clic en `actualizar.command`**. No tiene que hacer nada más.
