# Interfaz y experiencia

## Principios

- **Lenguaje claro primero, detalle técnico después.** Cada número va acompañado de una frase («Casi seguro que es real», «Muy inusual», «300 observaciones») y las fórmulas quedan en un apartado plegable «Ver detalle técnico».
- **Una sola fuente de palabras.** Las clases en español, los nombres de los modelos y las escalas viven en un vocabulario único que usan la API, la interfaz y este documento.
- **Se ve dónde está cada materia.** Una etiqueta discreta marca cada sección como *Inteligencia artificial* o *Visión y ML*.
- **Accesible.** Contraste AA en modo claro y oscuro, navegación con teclado, textos alternativos, ventanas emergentes que se cierran con Esc y atrapan el foco, y respeto por «reducir movimiento». Una prueba automática con axe revisa las ventanas y el recorrido.
- **Nada toma el control del scroll.** El recorrido «Cómo piensa SothiX» se navega con botones, flechas o deslizando, tiene indicador de pasos y «Saltar al resultado», y una vista con todos los pasos que se recorre con la rueda. Las animaciones son desvanecidos cortos; se quitaron las inclinaciones 3D y el desenfoque, y en celular el vidrio es más ligero.

{{ tabla('Escalas en palabras', ['Medida', 'Rangos y frase'], [
 ['Probabilidad de ser real (red neuronal)', '≥ 95 %: casi seguro que es real · ≥ 80 %: muy probablemente real · ≥ 60 %: probablemente real · ≥ 40 %: dudoso · ≥ 20 %: probablemente falso · menos: casi seguro que es falso'],
 ['Rareza (detector, de 0 a 1)', '≥ 0.8: muy inusual · ≥ 0.6: inusual · ≥ 0.4: algo inusual · menos: común'],
 ['Prioridad (agente, de 0 a 1)', '≥ 0.5: alta · ≥ 0.3: media · menos: baja']]) }}

## Navegación

{{ figura('mapa_navegacion', 'Mapa de navegación', ancho='88%') }}

{{ tabla('Páginas del sistema', ['Página', 'Para qué sirve'], [
 ['Panel', 'Indicadores y candidatos ordenados, con explicación de cómo leer la lista.'],
 ['Ficha del candidato', 'Las tres fotos explicadas, dónde miró la red, la curva de luz con «cómo leer», el razonamiento en frases, lo que dice cada modelo y la revisión humana.'],
 ['Cómo piensa SothiX', 'Recorrido animado de una alerta real en siete pasos, cada uno con su materia.'],
 ['Explorador del cielo', 'Esfera celeste a pantalla completa (canvas, sin WebGL) con constelaciones en español, estrellas, candidatos, «volar hasta», ficha lateral con imagen real del cielo y «el cielo de esta noche» (observatorio o ubicación, con permiso): horizonte, Luna y candidatos observables ahora. Táctil, con teclado y respetando «reducir movimiento».'],
 ['Mapa del cielo', 'Candidatos sobre todo el cielo; al elegir uno, vista rápida con una imagen real del cielo (DSS2 vía SkyView). El visor interactivo Aladin solo se ofrece si sus servidores y WebGL 2 están disponibles; si no, se explica por qué.'],
 ['Plan', 'Explicación en palabras y línea de tiempo de la noche.'],
 ['Modelos', 'Métricas explicadas, comparación con líneas base, matrices de confusión y gráficas que respetan el modo.'],
 ['Reto', '«¿Humano o IA?»: clasificar recortes del conjunto de prueba y comparar con la red.'],
 ['Pregúntale a SothiX', 'Conversación en lenguaje natural con sugerencias; cada respuesta muestra «De dónde sale» y «Ver por qué respondió así».'],
 ['Agujeros negros', 'Galería de imágenes reales (M87*, Sagitario A*, M87* polarizado y el centro de la Vía Láctea) con acercamiento animado, «¿cómo se obtuvo?», crédito y licencia, y la conexión honesta con los AGN y cuásares de SothiX (no detecta agujeros negros).'],
 ['Glosario', 'Palabras y tipos de objetos, con buscador.'],
 ['En vivo (centro de control)', 'Peticiones a ALeRCE por minuto frente al límite propio, esperas aplicadas, objetos nuevos, filas en Oracle, inferencias por segundo, bitácora transmitida desde el servidor y el botón «Ingerir más ahora». Un indicador permanente en el menú muestra los eventos por minuto.'],
 ['Extras', '«♪ Escuchar la curva» en la ficha (sonificación con Web Audio: más agudo = más brillante; apagado por defecto) y «Modo presentación (5 min)» en el menú «Más», con un guion de siete pasos y cronómetro.'],
 ['Bienvenida y sesión', 'Guía opcional de tres pasos (se puede saltar y reabrir) e inicio de sesión para marcar candidatos.']]) }}

## Wireframes

{{ figura('wireframe_panel', 'Wireframe del panel', ancho='46%') }}

{{ figura('wireframe_detalle', 'Wireframe de la ficha del candidato', ancho='46%') }}

## Capturas del sistema

Capturas con datos reales; de izquierda a derecha: escritorio en modo oscuro, escritorio en modo claro y celular. Las capturas de todas las páginas (también mapa, plan, modelos, reto y glosario) están en la carpeta 3_Wireframes_y_mockups de la entrega.

{% for clave, titulo in [('panel', 'Panel'), ('detalle', 'Ficha del candidato'), ('explorador', 'Explorador del cielo'), ('vivo', 'Centro de control en vivo'), ('preguntale', 'Pregúntale a SothiX'), ('galeria', 'Galería de agujeros negros')] %}
{% if clave in compuestas %}
{{ figura_ruta(compuestas[clave], titulo) }}

{% endif %}
{% endfor %}

## Guía de estilo

Fondos casi negros y grises fríos, un solo color de acento (el azul del logotipo), paneles de vidrio esmerilado y transiciones suaves con perspectiva. El menú superior es casi opaco para que se lea aunque pase una gráfica clara por detrás. La tipografía es Inter. Es un estilo propio, sin logotipos, tipografías ni marcas de terceros.

{{ tabla('Tokens de color', ['Token', 'Modo oscuro', 'Modo claro'], filas_tokens()) }}

{{ tabla('Contraste medido (WCAG AA exige 4.5:1)', ['Modo', 'Color', 'Sobre', 'Razón', 'Resultado'], filas_contraste(), clase='dic') }}
