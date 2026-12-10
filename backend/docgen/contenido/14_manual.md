# Manual de usuario

**Para qué sirve.** SothiX muestra cada noche los objetos del cielo que más conviene revisar y cuándo observarlos desde México, y explica qué hay en el cielo de tus fotos. Mirar no requiere cuenta; solo para marcar candidatos hay que iniciar sesión.

1. **Abre** `http://127.0.0.1:5173`. La portada tiene un solo botón, «Mira tu cielo» (paso 2). La primera vez aparece una guía de bienvenida de tres pasos; puedes saltarla y volver a abrirla desde el menú «Más» («Guía de bienvenida»). La barra tiene tres entradas (Mira tu cielo, Supernovas y Pregúntale); Cómo funciona, Explorador y En vivo están en el menú «Más».
2. **Mira tu cielo.** Elige o arrastra una foto del cielo, prueba un ejemplo o, desde el celular, toca «Tomar foto con la cámara» y acepta los permisos de ubicación y movimiento: la página envía con la foto el rumbo, el GPS y la hora. Si la imagen no parece el cielo, SothiX lo dice y explica por qué. Si la foto no trae fecha o lugar (por ejemplo, si llegó por WhatsApp), elige la fecha, la hora y un lugar de la lista. El resultado es una línea de resumen y tres bloques: «Momento» (fecha, lugar y si era de día, crepúsculo o noche), «Arriba» (Sol, Luna, constelaciones y objetos de SothiX) y «Tu cielo» (estrellas detectadas, marcadas en la foto, e índice de cielo oscuro). Para aportar tu observación marca la casilla de consentimiento: se guarda sin la foto y con el lugar redondeado.
3. **Lee Supernovas.** Los indicadores resumen lo analizado. La lista ya está ordenada: el primero es el más prometedor; cada fila dice qué tipo de objeto es, si parece real, qué tan rara es su curva y su prioridad. Más abajo, «Plan de esta noche» dice a qué hora observar cada candidato desde el observatorio elegido, a qué altura y qué tan lejos de la Luna.
4. **Abre un candidato.** «En pocas palabras» resume por qué está en ese lugar. Las tres fotos son la foto nueva, la de referencia y lo que cambió; a su lado, dónde miró la red. Debajo, la curva de luz, que también puedes escuchar.
5. **Marca candidatos** (con sesión): en la ficha, «Marcar como revisado» o «Descartar». Queda registrado quién y cuándo.
6. **Pregúntale** con tus palabras, por ejemplo «¿qué miro esta noche desde Cananea?»; cada respuesta dice de dónde sale.
7. **Cómo funciona** (menú «Más») recorre una alerta real paso a paso y, en «Los modelos», muestra sus métricas.
8. **Explorador** (menú «Más»): arrastra el cielo, «vuela hasta» un candidato y mira «el cielo de esta noche».
9. **En vivo** (menú «Más»): «Ingerir de ZTF» o «Ingerir de Rubin» pide hasta 6 objetos nuevos y muestra cada paso en la bitácora. Sin conexión, reproduce alertas guardadas y las marca «sin conexión».
10. **En el celular.** Con `make celular`, escanea el QR de la terminal: abre un enlace `https://….trycloudflare.com` que funciona mientras el comando siga encendido. En la misma red wifi también sirve `make web-celular`.
11. **Consulta la base en el admin** (profesor u operador). Abre `http://127.0.0.1:8000/api/admin/`, entra con la cuenta creada con `createsuperuser` y elige una tabla, por ejemplo «observaciones ciudadanas»; puedes filtrar, pero no modificar.
12. **Sin internet todo sigue.** Si se cae la conexión, un aviso dice «Funcionando con datos locales» y la fecha de la última ingesta; todas las páginas siguen con lo guardado.

