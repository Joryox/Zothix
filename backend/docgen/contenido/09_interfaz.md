# Interfaz y experiencia

## Principios

- **Una sola acción al entrar.** La portada tiene un solo botón grande, «📷 Mira tu cielo»; la barra superior solo tiene tres entradas (Mira tu cielo, Supernovas y Pregúntale) y las demás páginas están en el menú «Más», agrupadas en *Cómo funciona*, *Explorar* y *Jugar y aprender*.
- **Lenguaje claro primero, detalle técnico después.** Cada número va acompañado de una frase («Casi seguro que es real», «Muy inusual», «300 observaciones») y las fórmulas quedan en un apartado plegable «Ver detalle técnico».
- **Una sola fuente de palabras.** Las clases en español, los nombres de los modelos y las escalas viven en un vocabulario único que usan la API, la interfaz y este documento.
- **Se ve dónde está cada materia.** Una etiqueta discreta marca cada sección como *Inteligencia artificial* o *Visión y ML*.
- **Accesible.** Contraste AA en modo claro y oscuro, navegación con teclado, textos alternativos, ventanas emergentes que se cierran con Esc y atrapan el foco, y respeto por «reducir movimiento». Una prueba automática con axe revisa las ventanas y el recorrido.
- **Nada toma el control del scroll.** El recorrido «Cómo piensa SothiX» se navega con botones, flechas o deslizando, tiene indicador de pasos y «Saltar al resultado», y una vista con todos los pasos que se recorre con la rueda. Las animaciones son desvanecidos cortos; se quitaron las inclinaciones 3D y el desenfoque, y en celular el vidrio es más ligero.

Las cifras se traducen a palabras con escalas fijas:

- **Probabilidad de ser real** (red neuronal): casi seguro que es real (95 % o más), muy probablemente real (80 %), probablemente real (60 %), dudoso (40 %), probablemente falso (20 %) y casi seguro que es falso (menos).
- **Rareza** (detector, de 0 a 1): muy inusual (0.8 o más), inusual (0.6), algo inusual (0.4) y común (menos).
- **Prioridad** (agente, de 0 a 1): alta (0.5 o más), media (0.3) y baja (menos).

## Navegación

{{ figura('mapa_navegacion', 'Mapa de navegación', ancho='88%') }}

El sistema tiene estas páginas:

{{ lista_def([
 ['Portada', 'Una frase y un solo botón, «📷 Mira tu cielo»; debajo, dos accesos: «Supernovas por revisar» y «Pregúntale».'],
 ['Supernovas (panel)', 'En /panel: indicadores y lista ordenada de candidatos, con una explicación de cómo leerla.'],
 ['Ficha del candidato', 'Las tres imágenes explicadas, dónde miró la red, la curva de luz, el razonamiento en frases, lo que dice cada modelo y la revisión humana.'],
 ['Cómo piensa SothiX', 'Recorrido animado de una alerta real, paso a paso.'],
 ['Explorador del cielo', 'Esfera celeste interactiva con constelaciones, estrellas y candidatos, y una ficha lateral con imagen real del cielo.'],
 ['Mapa del cielo', 'Candidatos sobre todo el cielo, con vista rápida de cada uno.'],
 ['Plan', 'Horario de la noche explicado en palabras y en una línea de tiempo.'],
 ['Modelos', 'Métricas explicadas y comparación con las líneas base.'],
 ['Reto', '«¿Humano o IA?»: clasificar recortes y comparar con la red.'],
 ['Pregúntale a SothiX', 'Conversación en lenguaje natural; cada respuesta muestra de dónde sale.'],
 ['Agujeros negros', 'Galería de imágenes reales con su crédito, licencia y su relación con los núcleos galácticos activos.'],
 ['Glosario', 'Palabras y tipos de objetos, con buscador.'],
 ['En vivo', 'Centro de control: actividad del sistema en tiempo real e ingesta de objetos nuevos; sin conexión, reproduce alertas guardadas marcadas «sin conexión».'],
 ['Mira tu cielo', 'Subir o arrastrar una foto del cielo o, en el celular, tomarla con la cámara: entonces la página lee la brújula, el giroscopio y el GPS (hacia dónde apuntaba la cámara, a qué altura y desde dónde) y los envía con la foto; consentimiento explícito y resultados en tres tarjetas: «¿Dónde y cuándo?», «¿Qué hay arriba?» y «¿Qué tan oscuro está tu cielo?».'],
 ['Extras', 'Sonificación de la curva de luz y modo presentación.'],
 ['Bienvenida y sesión', 'Guía inicial opcional e inicio de sesión para marcar candidatos.']], 'paginas') }}

Cuando no hay conexión, un aviso permanente dice «Funcionando con datos locales» y la fecha de la última ingesta, y las imágenes del cielo que salen del recorte guardado del telescopio lo indican con una leyenda.

## Wireframes

{{ figura('wireframe_panel', 'Wireframe del panel', ancho='46%') }}

{{ figura('wireframe_detalle', 'Wireframe de la ficha del candidato', ancho='46%') }}

## Capturas del sistema

Capturas con datos reales; de izquierda a derecha: escritorio en modo oscuro, escritorio en modo claro y celular. Las capturas de todas las páginas (también mapa, plan, modelos, reto, glosario, en vivo, Pregúntale y la galería) están en la carpeta 3_Wireframes_y_mockups de la entrega.

{% for clave, titulo in [('inicio', 'Portada'), ('tucielo', 'Mira tu cielo'), ('panel', 'Supernovas (panel)'), ('detalle', 'Ficha del candidato'), ('explorador', 'Explorador del cielo')] %}
{% if clave in compuestas %}
{{ figura_ruta(compuestas[clave], titulo) }}

{% endif %}
{% endfor %}

## Guía de estilo

Fondos casi negros y grises fríos, un solo color de acento (el azul del logotipo), paneles de vidrio esmerilado y transiciones suaves con perspectiva. El menú superior es casi opaco para que se lea aunque pase una gráfica clara por detrás. La tipografía es Inter. Es un estilo propio, sin logotipos, tipografías ni marcas de terceros.

Los colores se definen una sola vez como variables (fondo, superficie, borde, texto, acento y los estados correcto, aviso y error), con un valor para el modo oscuro y otro para el claro. Todas las combinaciones de texto y fondo se midieron y cumplen el contraste AA de WCAG (al menos 4.5 a 1): una prueba automática lo comprueba en cada ejecución.
