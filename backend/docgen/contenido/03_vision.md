# Visión general del producto

{{ logo_sothix() }}

## Qué hace, en cinco pasos

{{ tabla('El flujo de SothiX', ['Paso', 'Qué ocurre', 'Materia'], [
 ['1. Recibe', 'Descarga alertas reales de ZTF desde ALeRCE con sus imágenes y su historial de brillo.', '—'],
 ['2. Filtra', 'Una red neuronal mira las tres imágenes de cada alerta y estima si es un objeto real o un defecto.', 'Visión y ML'],
 ['3. Entiende', 'Un clasificador lee la curva de luz y sugiere el tipo de objeto; un detector mide qué tan rara es.', 'Visión y ML'],
 ['4. Decide', 'Un agente combina reglas, probabilidad y lógica difusa para ordenar los candidatos y explicar por qué.', 'Inteligencia artificial'],
 ['5. Planea', 'Un planificador busca el mejor horario para observar cada candidato desde un observatorio mexicano.', 'Inteligencia artificial'],
 ['Y además: Mira tu cielo', 'La persona sube una foto de su cielo; SothiX calcula qué había arriba, cuenta las estrellas y estima qué tan oscuro es.', 'Ambas']]) }}

## Usuarios

{{ tabla('Usuarios del sistema', ['Usuario', 'Qué necesita', 'Cómo lo atiende SothiX'], [
 ['Revisor (astrónomo o estudiante)', 'Saber qué mirar primero y por qué', 'Panel, ficha explicada de cada candidato, mapa y plan de la noche'],
 ['Revisor con sesión', 'Dejar constancia de su decisión', 'Marcar revisado o descartado; queda registrado quién y cuándo'],
 ['Visitante o profesor', 'Entender cómo funciona', 'Bienvenida, «Cómo piensa SothiX», reto y glosario'],
 ['Estudiante o club de astronomía', 'Saber qué hay en su cielo y qué tan oscuro es', '«Mira tu cielo» con su foto; con su permiso, aporta la observación'],
 ['Profesor u operador técnico', 'Comprobar los datos; cargar, entrenar y operar', 'Admin de Django, comandos make, bitácora de ingesta y documentación regenerable']]) }}

## Contexto

{{ figura('c4_contexto', 'Contexto del sistema (nivel 1 del modelo C4)', ancho='92%') }}

## Datos, software de terceros y licencias

{{ tabla('Datos y componentes de terceros', ['Elemento', 'Origen', 'Uso en SothiX', 'Licencia o condición'], [
 ['Alertas, curvas de luz e imágenes', 'ZTF vía la API pública de ALeRCE', d.objetos ~ ' objetos, ' ~ d.detecciones ~ ' mediciones, ' ~ d.recortes ~ ' imágenes', 'Datos públicos; se cita la fuente y no se redistribuyen'],
 ['Clasificaciones de referencia', 'Clasificadores de ALeRCE', 'Etiquetas de entrenamiento y comparación', 'Igual que lo anterior'],
 ['Coordenadas de observatorios', 'UNAM (San Pedro Mártir) e INAOE (Cananea)', 'Cálculo de visibilidad (solo coordenadas guardadas; SothiX no se conecta a ellos)', 'Información pública'],
 ['Fotos del cielo', 'Los propios usuarios («Mira tu cielo»)', 'Análisis en memoria; nunca se guardan', 'Consentimiento explícito para guardar la observación'],
 ['Imágenes reales del cielo', 'Digitized Sky Survey 2 (STScI/AURA) vía SkyView (NASA)', 'Vista rápida de cada candidato; caché local comprimida', 'Uso educativo y sin lucro (CC BY-NC-SA 4.0)'],
 ['Visor interactivo del cielo', 'Aladin Lite, CDS (Estrasburgo)', 'Opcional, si sus servidores y WebGL 2 responden', 'LGPL-3.0'],
 ['Constelaciones y estrellas (mag ≤ 5)', 'd3-celestial (Olaf Frohn)', 'Explorador del cielo y «Mira tu cielo»', 'BSD-3-Clause'],
 ['Imágenes de agujeros negros', 'Event Horizon Telescope y ESO (boletines eso1907, eso2208, eso2105, eso0846)', 'Galería; enlace desde AGN y cuásares', 'CC BY 4.0, citando el crédito'],
 ['Tipografía Inter', 'The Inter Project Authors', 'Interfaz y este documento', 'SIL Open Font License 1.1']]) }}

## Otras fuentes públicas evaluadas

Se comprobó qué otras fuentes públicas se pueden consultar y en qué condiciones. Con la autorización del alumno, en la versión 3.1 se integró Rubin; las demás quedan documentadas con su motivo.

Fuentes consultadas el 18 de noviembre de 2026:

- **Rubin a través de ALeRCE.** API pública y sin cuenta con objetos, curvas de luz, probabilidades y recortes. Las alertas son públicas; solo hay que citar a ALeRCE y a Rubin. *Integrada en la versión 3.1.*
- **JPL (NASA): aproximaciones cercanas y cuerpos menores.** API pública sin llave. Pide uso moderado (una petición a la vez, con caché) y un contacto del responsable. *No integrada: requeriría un dato de contacto del alumno.*
- **Archivo de Exoplanetas de la NASA.** Servicio público sin llave, con datos abiertos y reconocimiento al archivo. *No integrada: no aporta a la tarea de SothiX.*
- **Rubin Science Platform.** Exige una cuenta de datos de Rubin y su acceso es restringido. *Descartada.*

{{ nota('Se había estimado alrededor de un día de ingesta y de uno a dos días de reentrenamiento. Lo medido fue menor: la API de ALeRCE para Rubin entrega también los recortes, así que la ingesta de ' ~ rubin.objetos ~ ' objetos tomó unos ' ~ rubin.minutos_ingesta ~ ' minutos, y entrenar y comparar los cinco modelos de visión tomó ' ~ ((m.rubin.segundos_entrenamiento / 60) | round(1) if m.rubin else '—') ~ ' minutos en CPU. Lo que no se pudo hacer es reentrenar el clasificador de curvas: ALeRCE todavía no publica etiquetas de curvas para Rubin. Rubin está en Chile: de sus objetos guardados, ' ~ rubin.al_norte_de_menos30 ~ ' están al norte de −30° de declinación, la zona que se alcanza a ver bien desde México.', 'Costo real de conectar Rubin') }}

## Supuestos y restricciones

- Las etiquetas públicas no son verdad absoluta: son reglas explícitas o clases de los clasificadores de ALeRCE. Los modelos se miden contra ellas y así se dice siempre.
- El interés científico de cada familia de objetos es un supuesto experto, escrito en la base de conocimiento y fácil de cambiar.
- Equipo sin GPU y con espacio limitado: se guarda una muestra, no el archivo completo.
- ALeRCE limita las peticiones: la ingesta usa pocas conexiones, pausas y esperas crecientes.
- No se puede suponer internet en una escuela: las fuentes externas solo sirven para actualizar, y todo lo demás funciona con lo guardado (sección 12).
