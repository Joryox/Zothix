# Seguridad, ética y limitaciones

## Seguridad

{{ tabla('Medidas de seguridad', ['Riesgo', 'Medida'], [
 ['Contraseñas robadas de la base', 'scrypt con sal aleatoria para las cuentas de SothiX; el admin de Django guarda las suyas con el hash de Django. Nunca se guarda la contraseña'],
 ['Robo de sesión', 'Token aleatorio en cookie httpOnly y SameSite estricto; en la base solo su hash; caduca en 8 horas'],
 ['Peticiones desde otros sitios', 'Cabecera propia X-SothiX en escrituras; la interfaz y la API comparten origen a través del proxy; el admin usa la protección CSRF de Django'],
 ['Adivinar contraseñas', 'Bloqueo tras 5 intentos fallidos en 15 minutos'],
 ['Credenciales en el repositorio', 'Secretos solo en .env (ignorado por git), incluida la clave de Django (DJANGO_SECRET_KEY)'],
 ['Escritura accidental en la base', 'Usuario SOTHIX_LECTOR solo de lectura y sin acceso a cuentas; el admin de Django muestra las tablas sin permitir agregar ni editar'],
 ['Entradas inválidas', 'Validación con los tipos de Django Ninja; error 422'],
 ['Fotos enormes o maliciosas', 'Límite de tamaño (5 MB en la ruta; Django rechaza cuerpos de más de 6 MB), solo JPEG, PNG o WebP, tope de píxeles contra «bombas de descompresión»; la foto se procesa en memoria y nunca se escribe a disco ni a la base'],
 ['Exponer dónde vive alguien', 'La observación se guarda solo con consentimiento y con latitud y longitud redondeadas a dos decimales (unos 1 km)'],
 ['Página incrustada en otro sitio', 'Cabecera X-Frame-Options: DENY'],
 ['Abuso del servicio externo', 'Concurrencia baja, pausa y espera creciente ante 429'],
 ['Ingestas en vivo repetidas', 'Candado, máximo 10 objetos y una ingesta por minuto; cabecera propia'],
 ['Preguntas maliciosas o enormes', 'Longitud máxima de 500 caracteres, validación y consultas con parámetros; el agente no ejecuta lo que se le escribe'],
 ['Abuso de las fuentes de imágenes', 'Una consulta por segundo a SkyView y caché local']], clase='dic') }}

Las medidas principales tienen una prueba automática que las protege.

{{ advertencia('En producción, la cookie debe marcarse como Secure (solo HTTPS), la cuenta de demostración debe eliminarse o cambiar de contraseña y DJANGO_DEBUG debe quedar en 0.') }}

## El túnel de `make celular`

`make celular` compila la interfaz, la sirve con `vite preview` en `127.0.0.1:4173` y la publica por un túnel temporal de Cloudflare con una dirección `https://….trycloudflare.com` y un código QR en la terminal. **Expone** la interfaz y la API pública `/api/v1`. **No expone** el admin de Django (`/api/admin`), Oracle ni la API directa: el túnel solo llega al servidor de vista previa, que reenvía `/api/v1`. **Límite:** cualquiera que tenga el enlace puede usar SothiX mientras el túnel esté encendido; escribir sigue exigiendo la cabecera propia y, para marcar candidatos, una sesión. Ctrl+C lo apaga y el enlace deja de existir.

## Autosuficiencia: ¿y si se cae algo?

Lo externo solo sirve para **actualizar**. Si falla, SothiX sigue con lo que ya tiene en Oracle, lo dice en pantalla y no se queda esperando: antes de usar una fuente comprueba si responde (con un tiempo máximo de unos segundos) y recuerda las fallas recientes. Se puede demostrar apagando el wifi.

{{ tabla('De qué depende SothiX', ['Parte', '¿Depende de alguien externo?', 'Qué pasa sin conexión'], [
 ['Inteligencia', 'No: modelos propios entrenados aquí en CPU; sin servicios de IA ni modelos de lenguaje', 'Todo igual'],
 ['Datos guardados', 'No: todo está en Oracle, dentro de Docker, en la misma computadora', 'Todo igual'],
 ['Infraestructura', 'No: corre en la laptop con Docker; no hay un servidor en la nube que se caiga', 'Todo igual; Oracle se reinicia solo y se respalda con Data Pump'],
 ['Alertas nuevas de telescopios', 'Sí, de ALeRCE: nadie tiene su propio telescopio', 'Se trabaja con lo guardado y se avisa; «En vivo» reproduce alertas guardadas marcadas «sin conexión»'],
 ['Imágenes del cielo', 'Sí, de SkyView la primera vez', 'Sale de la caché o, si no está, del recorte guardado del telescopio'],
 ['Una segunda fuente de datos', 'No: las fotos de los propios usuarios («Mira tu cielo»)', 'Funciona completa sin internet']], clase='dic') }}

Los observatorios de San Pedro Mártir y Guillermo Haro son solo coordenadas guardadas para planear; SothiX nunca se conecta a ellos. `GET /api/v1/salud/detalle` y el aviso de la interfaz dicen en todo momento si se trabaja en línea o con datos locales.

## Ética

**Un candidato no es un descubrimiento.** SothiX nunca reporta a catálogos oficiales; solo prepara objetos para que una persona decida, y cada ficha lo recuerda. Los datos son públicos y se cita su origen. La ubicación de «el cielo de esta noche» solo se pide con permiso del navegador, se usa para ese cálculo y no se guarda. Las conversaciones se guardan sin datos de la persona (solo un identificador aleatorio) para poder explicar cada respuesta.

**Las fotos de las personas.** En «Mira tu cielo» la foto nunca se guarda: solo los números que se calcularon (fase, estrellas, brillo del fondo, índice), y solo si la persona marca el consentimiento. El GPS de una foto puede revelar dónde vive alguien, por eso el lugar se redondea a unos 1 km antes de guardarlo, y la imagen marcada que regresa a la pantalla tampoco se guarda. La ubicación y la orientación del celular solo se piden al tocar «Tomar foto con la cámara», con permiso del navegador. El modo celular usa HTTPS con un certificado propio en la red local (sin él, el navegador no da esos sensores) y la API sigue escuchando solo en la computadora. No se guardan otros datos personales más allá del nombre de usuario de quien marca un candidato.

## Limitaciones

- Las etiquetas son reglas o clases de otro clasificador, no verdad absoluta.
- La muestra es pequeña ({{ d.objetos }} objetos) y reciente; las diferencias pequeñas entre modelos no son concluyentes.
- Los «falsos» son recientes y de una sola detección: la red puede aprender rasgos de época además de rasgos de forma.
- El agente usa supuestos expertos no calibrados con astrónomos.
- Se probó con alertas reales de Rubin, pero no con usuarios reales.
- «Mira tu cielo» no identifica cada estrella y su índice de cielo oscuro es relativo a cada celular, no una medida calibrada. La brújula del celular puede fallar de 10 a 20° cerca de metal.
- Las imágenes reales del cielo necesitan internet la primera vez; sin red se usa el recorte guardado del telescopio. Durante el desarrollo, los servidores de imágenes del CDS no respondían, por lo que el visor Aladin quedó como opcional.
