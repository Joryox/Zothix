# 16. Manuales

## 16.1 Manual de usuario

**Para qué sirve.** SothiX muestra cada noche los objetos del cielo que más conviene revisar y cuándo observarlos desde México. Usted solo lee y decide; el sistema no envía nada a nadie.

**Paso a paso.**

1. **Abra el sistema** en el navegador: `http://127.0.0.1:5173`. Verá primero el logotipo de SothiX y después el panel de la noche.
2. **Lea los indicadores.** Los cuatro números de arriba son: objetos analizados, detecciones guardadas, candidatos pendientes y objetos que el agente descartó con una regla.
3. **Mire la lista «Candidatos priorizados».** El primero es el más prometedor. Cada fila muestra el identificador, etiquetas como *raro* o *urgente*, la probabilidad de que sea real, su puntuación de anomalía y una barra de prioridad.
4. **Abra un candidato** con un clic. Verá tres recortes (ciencia: la imagen de la noche; plantilla: la imagen de referencia; diferencia: la resta, donde aparece lo nuevo), la curva de luz, la lista «Por qué este orden» y lo que opina cada modelo.
5. **Entre a «Plan de observación».** Elija el observatorio. La línea de tiempo muestra a qué hora observar cada candidato, a qué altura estará y qué tan lejos queda de la Luna. «Recalcular» repite la búsqueda.
6. **Entre a «Modelos»** para ver las métricas medidas de cada modelo frente a su línea base.
7. **Cambie de modo** con el botón de arriba a la derecha (claro u oscuro). El sistema recuerda su elección. Si su equipo pide «reducir movimiento», las animaciones se apagan solas.

{% for clave, titulo in [('panel', 'Panel de la noche'), ('detalle', 'Detalle de un candidato')] %}
{% if (clave ~ '_oscuro.png') in capturas_lista %}
{{ figura_ruta(capturas_dir ~ '/' ~ clave ~ '_oscuro.png', titulo ~ ' (referencia del manual)', 'Captura de pantalla del sistema SothiX.', ancho='80%') }}

{% endif %}
{% endfor %}

**Qué significa lo que ve.** Un candidato es una *sugerencia*. «Probabilidad de ser real» es lo que estima la red a partir de las imágenes; «anomalía» indica qué tan rara es la curva de luz frente al resto; «prioridad» mezcla ambas con el brillo, la antigüedad y el número de detecciones.

## 16.2 Manual de instalación y despliegue

**Requisitos.** Linux, Docker, Python 3.13 con `uv`, Node 20 o superior, y el contenedor Oracle `oracle23c` (imagen `container-registry.oracle.com/database/free`).

```
git clone <repositorio> sothix && cd sothix
make env          # crea .env con contraseñas aleatorias
make install      # dependencias de Python y de Node
docker start oracle23c
make db-init      # usuarios SOTHIX y SOTHIX_LECTOR
make migrate      # tablas
make db-lector    # permisos de lectura
make ingest       # muestra real de ALeRCE (tarda)
make entrenar     # modelos
make candidatos   # agente y plan de la noche
make demo         # API en :8000 e interfaz en :5173
```

Para apagar: `scripts/apagar.sh`. Para pruebas: `make test`.

**Despliegue (no realizado).** El archivo `infra/docker-compose.prod.yml` define Oracle, la API y el sitio estático. Faltaría: un **dominio**, un **servidor** con Docker, un **certificado HTTPS** (por ejemplo con un proxy inverso), copiar `.env` de producción con contraseñas nuevas, restringir el puerto de Oracle al interior de la red del servidor y programar la ingesta y el reentrenamiento. Nada de esto se ejecutó.

## 16.3 Manual técnico

**Estructura de carpetas.**

{{ tabla('Estructura del repositorio', ['Carpeta', 'Contenido'], [['backend/sothix', 'Código: ingesta, datos, visión, curvas, agente, API'], ['backend/sothix/agente', 'Motor de reglas, base de conocimiento y planificador'], ['backend/alembic', 'Migraciones del esquema de Oracle'], ['backend/docgen', 'Generador de diagramas y de este documento'], ['frontend/src', 'Interfaz React: páginas, componentes y estilos'], ['modelos', 'Resultados (figuras y métricas) y artefactos entrenados'], ['tests, frontend/src/__tests__', 'Pruebas'], ['docs', 'Fuentes de la documentación y material generado'], ['infra', 'Docker Compose de desarrollo y de producción'], ['scripts', 'Operación: usuarios Oracle, demostración, apagado']], 'Elaboración propia.') }}

**Comandos principales.**

{{ tabla('Comandos de make', ['Comando', 'Qué hace'], [['make env', 'Crea .env con secretos aleatorios'], ['make install', 'Instala dependencias'], ['make db-init, migrate, db-lector', 'Prepara Oracle'], ['make ingest', 'Descarga la muestra de ALeRCE'], ['make entrenar', 'Entrena visión y curvas'], ['make candidatos', 'Ejecuta el agente y el plan'], ['make demo', 'Enciende API e interfaz'], ['make test, make lint', 'Pruebas y linters'], ['make docs, make entrega, make guia', 'Documento PDF, carpeta de entrega y guía personal']], 'Makefile del proyecto.') }}

**Versiones de las herramientas** (leídas del entorno al generar el documento).

{{ tabla('Versiones de las herramientas principales', ['Herramienta', 'Versión'], versiones.items() | list, 'Entorno de Python del proyecto.') }}

**Variables de entorno.** `.env.example` documenta cada variable: conexión a Oracle, parámetros de ALeRCE (concurrencia y pausa) y carpeta de modelos. Nunca se sube `.env`.

**Reproducir el entrenamiento.** `make entrenar` usa semilla 7 y particiones por objeto; dos ejecuciones sobre los mismos datos dan las mismas particiones (probado).
