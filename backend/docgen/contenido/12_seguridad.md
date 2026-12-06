# Seguridad, ética y limitaciones

## Seguridad

{{ tabla('Medidas de seguridad', ['Riesgo', 'Medida'], [
 ['Contraseñas robadas de la base', 'scrypt con sal aleatoria; nunca se guarda la contraseña'],
 ['Robo de sesión', 'Token aleatorio en cookie httpOnly y SameSite estricto; en la base solo su hash; caduca en 8 horas'],
 ['Peticiones desde otros sitios', 'Cabecera propia X-SothiX en escrituras y CORS limitado a la interfaz local'],
 ['Adivinar contraseñas', 'Bloqueo tras 5 intentos fallidos en 15 minutos'],
 ['Credenciales en el repositorio', 'Secretos solo en .env (ignorado por git)'],
 ['Escritura accidental en la base', 'Usuario SOTHIX_LECTOR solo de lectura y sin acceso a cuentas'],
 ['Entradas inválidas', 'Validación con Pydantic; error 422'],
 ['Abuso del servicio externo', 'Concurrencia baja, pausa y espera creciente ante 429'],
 ['Ingestas en vivo repetidas', 'Candado, máximo 10 objetos y una ingesta por minuto; cabecera propia'],
 ['Preguntas maliciosas o enormes', 'Longitud máxima de 500 caracteres, validación y consultas con parámetros; el agente no ejecuta lo que se le escribe'],
 ['Abuso de las fuentes de imágenes', 'Una consulta por segundo a SkyView y caché local']], clase='dic') }}

Cada medida tiene una prueba automática que la protege.

{{ advertencia('En producción, la cookie debe marcarse como Secure (solo HTTPS) y la cuenta de demostración debe eliminarse o cambiar de contraseña.') }}

## Ética

**Un candidato no es un descubrimiento.** SothiX nunca reporta a catálogos oficiales; solo prepara objetos para que una persona decida, y cada ficha lo recuerda. Los datos son públicos y se cita su origen. La ubicación de «el cielo de esta noche» solo se pide con permiso del navegador, se usa para ese cálculo y no se guarda. Las conversaciones se guardan sin datos de la persona (solo un identificador aleatorio) para poder explicar cada respuesta. No se guardan otros datos personales más allá del nombre de usuario de quien marca un candidato.

## Limitaciones

- Las etiquetas son reglas o clases de otro clasificador, no verdad absoluta.
- La muestra es pequeña ({{ d.objetos }} objetos) y reciente; las diferencias pequeñas entre modelos no son concluyentes.
- Los «falsos» son recientes y de una sola detección: la red puede aprender rasgos de época además de rasgos de forma.
- El agente usa supuestos expertos no calibrados con astrónomos.
- Se probó con alertas reales de Rubin, pero no con usuarios reales.
- Las imágenes reales del cielo necesitan internet la primera vez (luego se sirven desde caché). Durante el desarrollo, los servidores de imágenes del CDS no respondían, por lo que el visor Aladin quedó como opcional.
