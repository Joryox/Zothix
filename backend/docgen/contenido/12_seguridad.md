# Seguridad, privacidad y limitaciones

## Seguridad

{{ tabla('Riesgos y medidas de seguridad', ['Riesgo', 'Medida', 'Dónde está'], [
 ['Robo de contraseñas de la base', 'Las contraseñas de las cuentas se guardan con scrypt y sal aleatoria (una forma de cifrado de un solo sentido); el administrador de Django usa el de Django. Nunca se guarda la contraseña', 'backend/sothix/core/seguridad.py'],
 ['Robo de sesión', 'Token aleatorio en una cookie que el código JavaScript no puede leer (httpOnly) y que no viaja desde otros orígenes (SameSite estricto); en la base solo se guarda su huella; caduca en 8 horas', 'backend/sothix/core/seguridad.py y backend/sothix/routers/cuentas.py'],
 ['Peticiones falsas desde otro origen', 'Cabecera propia X-SothiX obligatoria en las escrituras; la interfaz y la API comparten origen a través del reenvío de Vite; el administrador usa la protección CSRF de Django', 'backend/sothix/utils/auth.py'],
 ['Adivinar contraseñas', 'Bloqueo tras 5 intentos fallidos en 15 minutos (error 429)', 'backend/sothix/core/seguridad.py'],
 ['Contraseñas en el repositorio', 'Los secretos viven solo en el archivo .env, que git ignora, incluida la clave de Django', '.env.example (plantilla sin secretos)'],
 ['Escritura accidental en la base', 'Usuario SOTHIX_LECTOR solo de lectura y sin acceso a cuentas; el administrador de Django no permite agregar, editar ni borrar', 'scripts/db_lector.sh y backend/sothix_web/admin.py'],
 ['Datos inválidos', 'Django Ninja revisa la forma de cada dato recibido; si no cumple, responde 422', 'backend/sothix/schemas/'],
 ['Fotos enormes o maliciosas', 'Hasta 5 MB por foto (Django rechaza cuerpos de más de 6 MB), solo JPEG, PNG o WebP, y un tope de 60 millones de píxeles; la foto se procesa en memoria y nunca se escribe en disco ni en la base', 'backend/sothix/routers/tu_cielo.py y backend/sothix/services/ia/tu_cielo.py'],
 ['Revelar dónde vive alguien', 'La observación se guarda solo con consentimiento y con la latitud y la longitud redondeadas a dos decimales (cerca de 1 km)', 'backend/sothix/routers/tu_cielo.py'],
 ['Que otro dominio muestre el sistema dentro de un marco', 'Cabecera X-Frame-Options: DENY', 'backend/sothix_web/settings.py'],
 ['Abusar de ALeRCE', 'Pocas conexiones, pausa entre consultas y espera creciente ante el error 429', 'backend/sothix/services/ingest.py'],
 ['Ingestas en vivo repetidas', 'Candado, máximo 10 objetos y una ingesta por minuto; cabecera propia', 'backend/sothix/services/vivo.py'],
 ['Preguntas maliciosas o enormes', 'Máximo 500 caracteres y consultas con parámetros; el agente no ejecuta lo que se le escribe', 'backend/sothix/schemas/preguntale.py'],
 ['Abusar de SkyView', 'Al menos un segundo entre consultas y copia local de cada imagen', 'backend/sothix/services/cielo.py']], clase='dic') }}

{{ advertencia('Si el sistema se publicara en internet, la cookie debe marcarse como Secure (solo HTTPS), la cuenta de demostración debe borrarse o cambiar de contraseña y DJANGO_DEBUG debe quedar en 0.') }}

## El túnel de `make celular`

`make celular` (`scripts/celular.sh`) comprueba que el servidor responda, compila la interfaz, la sirve con `vite preview` en `127.0.0.1:4173` y la publica por un túnel temporal de Cloudflare con una dirección `https://….trycloudflare.com` y un código QR en la terminal. Si `cloudflared` no está instalado, lo descarga y comprueba su huella SHA-256 antes de usarlo.

- **Qué expone:** la interfaz y la API pública `/api/v1`.
- **Qué no expone:** el administrador de Django (`/api/admin/`), Oracle ni el puerto 8000. El túnel solo llega al servidor de vista previa, que reenvía únicamente `/api/v1` (`frontend/vite.config.ts`).
- **Límite:** cualquiera que tenga el enlace puede usar el sistema mientras el túnel esté encendido; escribir sigue exigiendo la cabecera propia y, para marcar candidatos, una sesión. Ctrl+C lo apaga y el enlace deja de existir.

## Funcionamiento sin conexión

Lo externo solo sirve para **actualizar**. Si falla, el sistema sigue con lo que ya tiene en Oracle, lo dice en pantalla y no se queda esperando: antes de usar una fuente comprueba si responde, con un tiempo máximo de unos segundos, y recuerda las fallas recientes (`backend/sothix/core/fuentes.py`). Se puede demostrar apagando el wifi.

{{ tabla('De qué depende el sistema', ['Parte', '¿Depende de alguien externo?', 'Qué pasa sin conexión'], [
 ['Inteligencia', 'No: modelos propios entrenados en esta computadora, sin servicios de inteligencia artificial ni modelos de lenguaje', 'Todo igual'],
 ['Datos guardados', 'No: todo está en Oracle, dentro de Docker, en la misma computadora', 'Todo igual'],
 ['Alertas nuevas de telescopios', 'Sí, de ALeRCE', 'Se trabaja con lo guardado y se avisa; «En vivo» reproduce alertas guardadas marcadas «sin conexión»'],
 ['Imágenes del cielo', 'Sí, de SkyView la primera vez', 'Sale de la copia local o, si no está, del recorte guardado del telescopio'],
 ['«Mira tu cielo»', 'No: la foto la da la persona y el cálculo astronómico es local', 'Funciona completa']], clase='dic') }}

`GET /api/v1/salud/detalle` (`backend/sothix/services/salud.py`) y el aviso «Funcionando con datos locales» dicen en todo momento si se trabaja en línea o con datos locales. Los observatorios de San Pedro Mártir y Guillermo Haro son solo coordenadas guardadas para planear; el sistema nunca se conecta a ellos.

## Privacidad y uso responsable

- **Un candidato no es un descubrimiento.** El sistema nunca reporta a catálogos oficiales; solo prepara objetos para que una persona decida, y cada ficha lo recuerda.
- **Las fotos de las personas.** En «Mira tu cielo» la foto nunca se guarda: solo los números que se calcularon (fase, estrellas, brillo del fondo, índice), y solo si la persona marca el consentimiento. El lugar se redondea antes de guardarlo.
- **Sensores del celular.** La ubicación y la orientación del celular solo se piden al tocar «Tomar foto con la cámara», con permiso del navegador. La ubicación de «El cielo de esta noche» en el explorador también se pide con permiso y no se guarda.
- **Conversaciones.** Se guardan sin datos de la persona, solo con un identificador al azar, para poder explicar cada respuesta.
- **Datos personales.** El único dato personal que se guarda es el nombre de usuario de quien marca un candidato.

## Limitaciones

- Las etiquetas de entrenamiento son reglas o clases de otro clasificador, no verdad absoluta.
- La muestra es pequeña ({{ d.objetos }} objetos) y reciente; las diferencias pequeñas entre modelos no son concluyentes.
- Las etiquetas de ZTF son débiles: «falso» es un objeto con una sola detección y puntaje del telescopio menor a 0.25, y «real» el que persiste o es un asteroide. La red puede aprender esa diferencia además de la forma.
- El agente usa supuestos sobre el interés de cada tipo de objeto que no se han calibrado con astrónomos.
- El clasificador de curvas y el detector de rarezas no se aplican a Rubin.
- «Mira tu cielo» no identifica cada estrella y su índice de cielo oscuro depende de cada celular; no es una medida calibrada. La brújula del celular puede fallar cerca de objetos de metal.
- El filtro «¿es cielo?» acepta fotos cuya mitad de arriba es lisa y de color de cielo aunque no sean cielo.
- Las imágenes reales del cielo necesitan internet la primera vez; sin red se usa el recorte guardado del telescopio.
- El sistema corre en una sola computadora; no está publicado en internet.
