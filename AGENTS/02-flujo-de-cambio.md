# 02 — Flujo de cambio (de la petición al merge)

Sigue los pasos en orden. Cada paso tiene un **criterio de salida**: no avances hasta cumplirlo.

## 1. Entender la petición
- Reformula la petición en 2–3 líneas: qué cambia para la persona usuaria y qué no.
- Revisa si choca con alguna regla de `01-contexto.md`. Si choca, **pregunta** antes de seguir.
- Decide el tipo de versión ([SemVer](https://semver.org/lang/es/)):

| Tipo | Cuándo | Ejemplo |
|---|---|---|
| **PATCH** `1.3.0 → 1.3.1` | Corrección de bug o de documentación, sin cambio de comportamiento esperado. | IVA mal sumado en un caso borde. |
| **MINOR** `1.3.0 → 1.4.0` | Funcionalidad nueva compatible con lo anterior; opción nueva con valor por defecto. | Nueva advertencia o columna opcional. |
| **MAJOR** `1.3.0 → 2.0.0` | Rompe algo: la persona usuaria debe actuar, cambia el formato del Excel o se elimina una opción. | Cambiar el nombre de los Excel sin compatibilidad. |

**Criterio de salida:** sabes qué archivos tocar y qué número de versión usar.

## 2. Crear la rama
```bash
git switch main
git pull --ff-only
git switch -c feat/descripcion-corta     # feat/ fix/ docs/ chore/
git config core.fileMode true            # en la máquina de desarrollo: que Git vea los cambios de chmod
```
> `make setup` / `instalar.command` ponen `core.fileMode false` (correcto en la Mac de la persona usuaria).
> En una copia de desarrollo vuelve a ponerlo en `true`; si no, Git ignora `chmod +x`.
**Criterio de salida:** `git status` limpio, en la rama nueva.

## 3. Escribir la prueba primero
- Bug: una prueba que **falle** reproduciendo el bug.
- Funcionalidad: pruebas del comportamiento esperado, incluidos los casos borde.
- Si necesitas un CFDI nuevo, crea un XML **anonimizado** en `tests/fixtures/` copiando la estructura de uno existente.
- Usa los fixtures de `tests/conftest.py` (`entorno`, `copiar`) en lugar de rutas reales.

**Criterio de salida:** `make test` falla solo por la prueba nueva.

## 4. Implementar
- Cambia lo mínimo necesario y respeta el estilo del archivo.
- Mensajes para la persona usuaria: en español, simples, con la acción a tomar.
- Si agregas una opción en `config.ini`:
  1. Valor por defecto en `config.py` (`fallback=` u `obtener(..., defecto)`).
  2. Documentarla con comentario en `config.example.ini`.
  3. Si el asistente debe preguntarla, agregarla en `setup.py`.

**Criterio de salida:** `make test` pasa completo.

## 5. Versión y CHANGELOG
Escribe el número nuevo en `VERSION` y agrega arriba en `CHANGELOG.md` la sección `## [X.Y.Z] - AAAA-MM-DD` con viñetas
**en lenguaje de la persona usuaria** (`### Añadido`, `### Cambiado`, `### Corregido`). La primera sección se muestra al actualizar.

## 6. Documentación
| Si cambió… | Actualiza |
|---|---|
| Algo que la persona usuaria ve o hace | `GUIA_USUARIO.md`: **máximo una página**, frases cortas, sin términos técnicos. Los detalles técnicos van en `README.md` o `AGENTS/05-soporte.md`. |
| Arquitectura, reglas, comandos de desarrollo | `README.md` y `AGENTS/01-contexto.md` |
| Opciones de configuración | `config.example.ini` |

## 7. Verificar
```bash
make verificar
```
Corre las pruebas y comprueba que `VERSION` subió, que `CHANGELOG.md` no tiene `TODO` y que los `.command` son ejecutables.
**Criterio de salida:** termina con `✅`.

## 8. Commit, push y PR
```bash
git add -A
git status            # revisa que NO haya config.ini, facturas, *.xlsx con datos, backups/ ni logs/
git commit -m "Versión X.Y.Z: descripción corta"
git push -u origin feat/descripcion-corta
gh pr create --fill   # completa la plantilla (.github/pull_request_template.md)
```
- Espera el CI (**Pruebas**: pytest en macOS y en Python 3.9; **VERSION, CHANGELOG y permisos**).
- Si falla, corrige en la misma rama y vuelve a hacer push.

**Criterio de salida:** PR con CI en verde y la checklist de la plantilla del PR completa.

## 9. Merge
- Lo aprueba la persona responsable del repositorio (el agente no hace merge sin autorización explícita).
- Usa **Squash and merge** o **Merge commit**; nunca reescribas `main`.

## 10. Después del merge
Continúa en `04-publicar-y-verificar.md`.
