# Cómo colaborar

1. `git pull` antes de empezar y trabaja en una rama: `git switch -c mi-cambio`.
2. Si el cambio es grande, escribe o actualiza su especificación en `specs/` (qué pregunta responde, requisitos, cómo se prueba).
3. Antes de subir: `make test` y `make lint` en verde. Si cambias tablas, rutas o requisitos, corre `make coherencia`.
4. Documenta en el mismo cambio: `backend/docgen/contenido/` (documento), `docs/fuentes/requisitos.yaml` y, si aplica, `CHANGELOG.md`.
5. Revisa `git status` y `git diff --stat`: **nunca** subas `.env`, contraseñas, tokens ni la guía personal.
6. Abre un Pull Request y pide revisión a tu compañero.

Mensajes de commit en español y en una línea: `feat(...)`, `fix(...)`, `docs(...)`.
