# Instrucciones para agentes

Antes de cambiar cualquier cosa en este repositorio, lee la carpeta [`AGENTS/`](AGENTS/README.md):

1. [`AGENTS/01-contexto.md`](AGENTS/01-contexto.md): qué es la herramienta, arquitectura y reglas obligatorias.
2. [`AGENTS/02-flujo-de-cambio.md`](AGENTS/02-flujo-de-cambio.md): rama → prueba → código → versión → PR.
3. [`.github/pull_request_template.md`](.github/pull_request_template.md): lo que debe cumplirse antes del merge.

Comandos clave: `make test`, `make verificar`.
Nunca subas `config.ini`, facturas, Excel con datos, `backups/` ni `logs/`. Nunca hagas `push --force` a `main`.
