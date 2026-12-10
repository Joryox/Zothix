# Descripción general del sistema

{{ logo_sothix() }}

## Qué hace, en cinco pasos

{{ tabla('El trabajo del sistema, de la alerta al plan', ['Paso', 'Qué ocurre', 'Dónde se ve'], [
 ['1. Recibe', 'Descarga alertas reales de ZTF y de Rubin desde ALeRCE, con sus imágenes y su historial de brillo, y las guarda en Oracle.', '«En vivo»'],
 ['2. Filtra', 'Una red neuronal mira las tres imágenes de cada alerta y estima si es un objeto real o un defecto de la cámara.', 'Ficha del candidato'],
 ['3. Entiende', 'Un clasificador lee la curva de luz y sugiere el tipo de objeto; un detector mide qué tan rara es.', 'Ficha del candidato'],
 ['4. Decide', 'Un agente combina reglas, probabilidad y lógica difusa para ordenar los candidatos y explicar por qué.', '«Supernovas»'],
 ['5. Planea', 'Un planificador busca el mejor horario para observar cada candidato desde un observatorio mexicano.', '«Plan de esta noche», dentro de «Supernovas»'],
 ['Además', 'La persona sube una foto de su cielo; el sistema revisa que sea cielo, calcula qué había arriba, cuenta las estrellas y estima qué tan oscuro es.', '«Mira tu cielo»']]) }}

## Usuarios

{{ tabla('Usuarios del sistema', ['Usuario', 'Qué necesita', 'Cómo lo atiende el sistema'], [
 ['Revisor (estudiante o astrónomo)', 'Saber qué mirar primero y por qué', '«Supernovas» (con el plan de esta noche), ficha explicada de cada candidato y «Explorador»'],
 ['Revisor con sesión', 'Dejar constancia de su decisión', 'Marcar un candidato como revisado o descartado; queda registrado quién y cuándo'],
 ['Estudiante o club de astronomía', 'Saber qué hay en su cielo y qué tan oscuro es', '«Mira tu cielo» con su foto; con su permiso, aporta la observación'],
 ['Visitante o profesor', 'Entender cómo funciona', 'Portada, «Cómo funciona» y la definición de cada término al tocarlo'],
 ['Operador técnico', 'Encender, cargar datos, entrenar y revisar la base', 'Comandos make, administrador de Django y pantalla «En vivo»']]) }}

## Contexto

El sistema se relaciona con dos tipos de personas y con tres servicios externos. Los servicios externos solo sirven para traer datos nuevos; sin ellos el sistema sigue funcionando con lo que ya guardó.

{{ figura('c4_contexto', 'Contexto del sistema (nivel 1 del modelo C4)', ancho='92%') }}

## Datos y componentes de terceros

{{ tabla('Datos y componentes de terceros', ['Elemento', 'Origen', 'Uso en el sistema', 'Licencia o condición'], [
 ['Alertas, curvas de luz e imágenes', 'ZTF y Rubin, a través de la API pública de ALeRCE', d.objetos ~ ' objetos, ' ~ d.detecciones ~ ' mediciones, ' ~ d.recortes ~ ' imágenes', 'Datos públicos; se cita la fuente y no se redistribuyen'],
 ['Clasificaciones de referencia', 'Clasificadores de ALeRCE', 'Etiquetas de entrenamiento y comparación', 'Igual que lo anterior'],
 ['Coordenadas de los observatorios', 'UNAM (San Pedro Mártir) e INAOE (Guillermo Haro, Cananea)', 'Cálculo de visibilidad (solo coordenadas guardadas; el sistema no se conecta a ellos)', 'Información pública'],
 ['Fotos del cielo', 'Los propios usuarios («Mira tu cielo»)', 'Análisis en memoria; nunca se guardan', 'Consentimiento explícito para guardar la observación'],
 ['Imágenes reales del cielo', 'Digitized Sky Survey 2 a través de SkyView (NASA)', 'Vista rápida de cada candidato, con copia local', 'Uso educativo y sin fines de lucro'],
 ['Constelaciones y estrellas', 'd3-celestial (archivo frontend/public/datos/cielo_base.json)', 'Esfera celeste de «Explorador» y nombres en español de «Mira tu cielo»', 'BSD-3-Clause'],
 ['Tipografía Inter', 'The Inter Project Authors', 'Interfaz y este documento', 'SIL Open Font License 1.1']]) }}

## Supuestos y restricciones

- Las etiquetas con que se entrenan los modelos no son verdad absoluta: son reglas escritas o clases de los clasificadores de ALeRCE. Los modelos se miden contra ellas y así se dice siempre.
- El interés científico de cada familia de objetos es un supuesto, escrito en la base de conocimiento del agente (`backend/sothix/services/ia/agente/base_conocimiento.yaml`) y fácil de cambiar.
- Equipo sin tarjeta gráfica y con espacio limitado: se guarda una muestra, no el archivo completo de alertas.
- ALeRCE limita las consultas: la descarga usa pocas conexiones, pausas y esperas crecientes.
- No se puede suponer que hay internet: las fuentes externas solo sirven para actualizar, y todo lo demás funciona con lo guardado (capítulo 12).
- El sistema no reporta nada a catálogos oficiales: solo prepara candidatos para que una persona decida.
