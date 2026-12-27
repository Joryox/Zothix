# SothiX: guía para trabajar en el código

SothiX reconoce estrellas, constelaciones, planetas y la Luna en una foto del cielo de noche.
Servidor: Django y Oracle (`backend/`). Interfaz: React (`frontend/`). Los pasos del análisis están en
`backend/sothix/services/ia/`.

## Comandos de comprobación

| Comando | Qué comprueba |
|---|---|
| `make demo` | Enciende el sistema en http://127.0.0.1:5173 (se apaga con `scripts/apagar.sh`) |
| `make lint` | Estilo del código, servidor e interfaz |
| `make test` | Pruebas del servidor y de la interfaz |
| `make coherencia` | Que la base, el código, los diagramas y el documento digan lo mismo |
| `make evaluar` | Vuelve a medir el reconocimiento. Obligatorio si cambian los pasos 1 a 5 |

## Reglas fijas

- Haz solo lo que se pidió. Si hay una idea mejor, propónla al final en una línea.
- No borres datos, tablas, contenedores ni archivos sin un sí explícito en esa conversación.
- No hagas `git push`. Tampoco pidas contraseñas ni llaves, ni las escribas en la conversación.
- El repositorio es público. Nunca subas `.env`, `deploy/servidor.env`, `.pem`, `.dmp` ni `guia_personal/`.
- No inventes cifras, personas, fuentes ni revisiones. Las cifras salen de las mediciones, no se escriben a mano.
- No marques una foto o una ficha como revisada si no la revisó una persona.
- Las fotos de `tests/fotos/examen` solo sirven para calificar. No ajustes el programa mirándolas.
- No edites `docs/generado/` a mano.
- Antes de instalar algo, revisa su licencia y si de verdad hace falta.
- Un cambio a la vez, con su commit. Si cambia algo, cambian también la pantalla, el diagrama y el documento.
- Comprueba cada cambio con una prueba, un comando o una captura, y reporta el resultado tal como salió.
- Escribe en español sencillo, con frases cortas. Di «el sistema».
