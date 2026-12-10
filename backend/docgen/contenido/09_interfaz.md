# Interfaz: las pantallas del sistema

La interfaz es el cliente del sistema: está hecha con React y TypeScript en `frontend/src/`. Cada pantalla es un archivo de `frontend/src/pages/` y las direcciones se definen en `frontend/src/App.tsx`. Cada pantalla se descarga solo cuando se abre.

## Principios

- **Una sola acción al entrar.** La portada tiene un solo botón grande, «Mira tu cielo». La barra superior tiene tres entradas (Mira tu cielo, Supernovas y Pregúntale) y el menú «Más» lleva a las otras tres pantallas: Cómo funciona, Explorador y En vivo.
- **Lenguaje claro primero, detalle técnico después.** Cada número va con una frase («Casi seguro que es real», «Muy inusual», «300 obs.») y las fórmulas quedan en un apartado plegable, «Ver detalle técnico».
- **Una sola fuente de palabras.** Los nombres de las clases en español, los nombres de los modelos y las escalas viven en un solo archivo (`backend/sothix/setup/vocabulario.yaml`) que usan la API, la interfaz y este documento.
- **Accesible.** Contraste suficiente en modo claro y oscuro, uso con teclado, textos alternativos en las imágenes, ventanas que se cierran con Esc y respeto por la opción «reducir movimiento» del equipo. Una prueba automática con la herramienta axe revisa las ventanas y el recorrido.
- **Nada toma el control de la pantalla.** El recorrido de «Cómo funciona» se avanza con botones, flechas del teclado o deslizando, y tiene «Saltar al resultado».

Las cifras se traducen a palabras con escalas fijas:

- **Probabilidad de ser real** (red neuronal): casi seguro que es real (95 % o más), muy probablemente real (80 %), probablemente real (60 %), dudoso (40 %), probablemente falso (20 %) y casi seguro que es falso (menos).
- **Rareza** (detector, de 0 a 1): muy inusual (0.8 o más), inusual (0.6), algo inusual (0.4) y común (menos).
- **Prioridad** (agente, de 0 a 1): alta (0.5 o más), media (0.3) y baja (menos).

## Mapa de navegación

{{ figura('mapa_navegacion', 'Mapa de navegación entre pantallas', ancho='88%') }}

Además de las pantallas, hay ventanas que se abren encima: la guía de bienvenida (tres pasos, aparece la primera vez), el inicio de sesión, la vista rápida de un candidato y la definición de cada término técnico al tocarlo. El menú «Más» también tiene el modo presentación (seis pasos en cinco minutos), la guía de bienvenida, el cambio entre modo claro y oscuro, y «Entrar» o «Salir». Junto al menú, un indicador muestra cuántos eventos registró el sistema en el último minuto y lleva a «En vivo».

Cuando el sistema trabaja sin conexión, un aviso permanente dice «Funcionando con datos locales» y la fecha de la última ingesta (`frontend/src/components/EstadoLocal.tsx`).

## Las ocho pantallas

Las capturas son del sistema funcionando con datos reales; de izquierda a derecha: escritorio en modo oscuro, escritorio en modo claro y celular.

{% set pantallas = [
 ('inicio', 'Portada', '/', 'Inicio.tsx', 'El título «Toma una foto del cielo», una frase que dice que la foto no se guarda, el botón «Mira tu cielo» y dos accesos: «Supernovas por revisar» y «Pregúntale a SothiX».'),
 ('tucielo', 'Mira tu cielo', '/tu-cielo', 'TuCielo.tsx', 'Permite elegir o arrastrar una foto, probar uno de los ejemplos o, en el celular, «Tomar foto con la cámara». Tiene la casilla de consentimiento «Guardar mi observación (sin la foto) en el registro ciudadano de cielos de México» y el botón «Analizar mi cielo». El resultado es una línea de resumen y tres bloques: «Momento», «Arriba» y «Tu cielo». Si la imagen no parece el cielo, dice «Esto no parece el cielo: apunta tu cámara hacia arriba» y explica por qué. Si faltan la fecha o el lugar, los pide. Abajo cuenta cuántas observaciones ciudadanas hay guardadas.'),
 ('panel', 'Supernovas', '/panel', 'Panel.tsx', 'Cuatro indicadores (objetos, mediciones, por revisar y descartados), la lista de candidatos ordenada por prioridad (se ven 10 y el botón «Ver los…» muestra todos) y la sección «Plan de esta noche», con un selector de observatorio, una línea de tiempo de la noche y la lista de horarios con la altura de cada candidato. Tocar un candidato abre su vista rápida; «Ficha →» abre su ficha.'),
 ('detalle', 'Ficha del candidato', '/candidato/:id', 'Candidato.tsx', 'El nombre del objeto y su tipo; «En pocas palabras» con el razonamiento del agente en frases; «Las fotos de la alerta» (foto nueva, referencia, diferencia y «Dónde miró la red»); «Curva de luz», que también se puede escuchar; «Qué dice cada modelo», con las clasificaciones de ALeRCE; y «Revisión humana», con los botones para marcar el candidato si hay sesión.'),
 ('como-funciona', 'Cómo funciona', '/como-funciona', 'ComoPiensa.tsx', 'Un selector de alerta y el recorrido de esa alerta real en siete pasos más el resultado, con «← Anterior», «Siguiente →», «Reproducir», «Todos los pasos» y «Saltar al resultado». Debajo, la sección «Los modelos» con las métricas de cada modelo frente a su línea base y ejemplos de Grad-CAM.'),
 ('explorador', 'Explorador', '/explorador', 'Explorador.tsx', 'Una esfera celeste que se arrastra y se acerca, con constelaciones, estrellas y candidatos (círculos para ZTF, rombos para Rubin). Tiene «Volar hasta…» un candidato, una ficha lateral con la imagen real del cielo alrededor del candidato y «El cielo de esta noche», que calcula qué hay sobre el horizonte desde un observatorio o desde la ubicación de la persona.'),
 ('preguntale', 'Pregúntale', '/preguntale', 'Preguntale.tsx', 'Una conversación: la persona escribe su pregunta (hasta 500 caracteres) o toca una sugerencia. Cada respuesta dice «De dónde sale» y con qué confianza entendió la pregunta.'),
 ('vivo', 'En vivo', '/vivo', 'Vivo.tsx', 'Indicadores leídos de la bitácora (peticiones a ALeRCE por minuto, esperas por error 429, objetos nuevos y milisegundos por inferencia), los botones «Ingerir de ZTF» e «Ingerir de Rubin» con su barra de avance, las filas de cada tabla en Oracle y la bitácora de eventos en tiempo real. Sin conexión con ALeRCE, reproduce alertas guardadas y lo dice.')] %}
{% for clave, titulo, ruta, archivo, texto in pantallas %}
### {{ titulo }} (`{{ ruta }}`)

{{ texto }} Archivo: `frontend/src/pages/{{ archivo }}`.

{% if clave in compuestas %}
{{ figura_ruta(compuestas[clave], titulo ~ ' en modo oscuro, modo claro y celular') }}
{% endif %}

{% endfor %}

## Wireframes

Un **wireframe** es un esquema de la pantalla con solo sus bloques, sin colores ni datos.

{{ figura('wireframe_panel', 'Wireframe de «Supernovas»', ancho='46%') }}

{{ figura('wireframe_detalle', 'Wireframe de la ficha del candidato', ancho='46%') }}

## Guía de estilo

Fondos casi negros y grises fríos, un solo color de acento (el azul del logotipo), paneles de vidrio esmerilado y transiciones cortas. La tipografía es Inter. Los colores se definen una sola vez como variables en `frontend/src/styles/tokens.css` (fondo, superficie, borde, texto, acento y los estados correcto, aviso y error), con un valor para el modo oscuro y otro para el claro. Todas las combinaciones de texto y fondo cumplen el contraste AA de WCAG (al menos 4.5 a 1), la norma internacional de accesibilidad; la prueba `tests/test_contraste.py` lo comprueba en cada ejecución.
