# SothiX

**Toma una foto del cielo y descubre qué estás viendo.**

SothiX reconoce estrellas, constelaciones, planetas y la Luna en una foto del cielo de noche. Si la foto es de día, reconoce el Sol. Subes la foto desde el navegador. El servidor separa el cielo de techos y árboles, encuentra las estrellas y las compara con un catálogo de 5 044. Te devuelve la misma foto con todo dibujado encima. Si no está seguro, lo dice.

Es un sistema cliente-servidor: el servidor (Django y Oracle) calcula y guarda; el navegador (React) manda la foto y dibuja la respuesta.

Proyecto del Tecnológico de Estudios Superiores de Huixquilucan para *Inteligencia artificial* y *Visión por computadora y machine learning*.

## Cómo se enciende

Si ya está instalado:

```
make demo             # enciende Oracle, la API y la interfaz
scripts/apagar.sh     # apaga la API y la interfaz
```

Después abre http://127.0.0.1:5173. En una computadora nueva, sigue [INSTALACION.md](INSTALACION.md). Para ponerlo en un servidor de AWS, sigue [docs/despliegue.md](docs/despliegue.md). `make help` muestra todos los comandos.

## Mapa de carpetas

| Carpeta | Qué hay |
|---|---|
| `backend/sothix/services/ia/` | La inteligencia: los pasos que analizan la foto, uno por archivo |
| `backend/sothix/routers/` | Las rutas de la API |
| `backend/sothix_web/` | Django: las tablas, el admin y los comandos |
| `backend/docgen/` | Lo que genera el documento en PDF y sus diagramas |
| `frontend/` | La interfaz |
| `deploy/` | Los archivos del servidor: Oracle, la API y Caddy en contenedores |
| `scripts/` | Encender, apagar, respaldar y desplegar |
| `fotos_entrenamiento/` | Las fotos con las que aprendió el modelo, con su autor y su licencia |
| `tests/` | Las pruebas automáticas y sus fotos |
| `docs/` | Los objetivos, los requisitos, el glosario y la guía de despliegue |

## Dónde está el documento

El PDF se genera con `make docs` y queda en `Entrega_SothiX/Documentacion_SothiX.pdf`. Ahí están los objetivos, los diagramas, la base de datos, las pruebas y los resultados.

## Licencias

El catálogo y las figuras son de [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3). Las fotos son de Wikimedia Commons; cada una dice su autor y su licencia en `fotos_entrenamiento/wikimedia/CREDITOS.md`, `tests/fotos/CREDITOS.md` y `frontend/public/ejemplos/CREDITOS.md`. No se usa código de Stellarium.
