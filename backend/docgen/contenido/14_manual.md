# Manual de usuario

**Para qué sirve.** SothiX muestra cada noche los objetos del cielo que más conviene revisar y cuándo observarlos desde México. Mirar no requiere cuenta; solo para marcar candidatos hay que iniciar sesión.

1. **Abre** `http://127.0.0.1:5173`. La portada tiene un solo botón, «📷 Mira tu cielo» (paso 10). La primera vez aparece una guía de bienvenida de tres pasos que empieza por la foto; puedes saltarla y volver a abrirla con el botón «?». La barra tiene tres entradas (Mira tu cielo, Supernovas y Pregúntale); las demás páginas de este manual están en el menú «Más».
2. **Lee el panel** (entrada «Supernovas» de la barra). Los cuatro números son objetos analizados, mediciones, candidatos por revisar y descartados. La lista ya está ordenada: el primero es el más prometedor. Cada fila dice qué tipo de objeto es, si parece real, qué tan rara es su curva y su prioridad.
3. **Abre un candidato.** «En pocas palabras» resume por qué está en ese lugar. Las tres fotos son la foto nueva, la de referencia y lo que cambió; a su lado, dónde miró la red. Debajo, la curva de luz con su recuadro «Cómo leer esta gráfica».
4. **Sigue «Cómo piensa SothiX»** para ver el recorrido completo de una alerta. Puedes reproducirlo automáticamente.
5. **Explora el mapa.** Da clic en un punto para ver la ficha y, con internet, el cielo real a su alrededor.
6. **Consulta el plan** para saber a qué hora observar cada candidato, a qué altura y qué tan lejos de la Luna.
7. **Juega el reto** para comparar tu ojo con el de la red.
8. **Marca candidatos** (con sesión): en la ficha, «Marcar como revisado» o «Descartar». Queda registrado quién y cuándo.
9. **Mira el centro «En vivo».** «Ingerir de ZTF» o «Ingerir de Rubin» pide hasta 6 objetos nuevos y muestra cada paso en la bitácora. La etiqueta ZTF o Rubin de cada candidato dice de qué telescopio viene. Sin conexión, reproduce alertas guardadas y las marca «sin conexión».
10. **Mira tu cielo.** Abre «Mira tu cielo» y sube o arrastra una foto del cielo tomada con tu celular. Desde el celular (con la interfaz abierta por `make web-celular`), toca «📷 Tomar foto con la cámara» y acepta los permisos de ubicación y movimiento: la página muestra hacia dónde apuntas y envía con la foto el rumbo, el GPS y la hora. Si la foto no trae fecha o lugar (por ejemplo, si llegó por WhatsApp), elige la fecha, la hora y un lugar de la lista. Lee las tres tarjetas: «¿Dónde y cuándo?» (fecha, lugar y si era de día, crepúsculo o noche), «¿Qué hay arriba?» (Sol, Luna, constelaciones y objetos de SothiX; con brújula, los que estaban hacia donde apuntaste) y «¿Qué tan oscuro está tu cielo?» (estrellas detectadas, marcadas en la foto, e índice de cielo oscuro). Si quieres aportar tu observación, marca la casilla de consentimiento: se guarda sin la foto y con el lugar redondeado.
11. **Consulta la base en el admin** (profesor u operador). Abre `http://127.0.0.1:8000/api/admin/`, entra con la cuenta de administrador creada con `createsuperuser` y elige una tabla, por ejemplo «observaciones ciudadanas»; puedes filtrar, pero no modificar.
12. **Sin internet todo sigue.** Si se cae la conexión, un aviso dice «Funcionando con datos locales» y la fecha de la última ingesta; todas las páginas siguen con lo guardado.

{% if 'panel' in compuestas %}{{ figura_ruta(compuestas['panel'], 'Panel de la noche (referencia del manual)') }}{% endif %}

{% if 'glosario' in compuestas %}{{ figura_ruta(compuestas['glosario'], 'Glosario con buscador') }}{% endif %}
