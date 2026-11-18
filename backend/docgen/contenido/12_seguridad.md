# Seguridad, ética y limitaciones

## Seguridad

{{ tabla('Medidas de seguridad', ['Riesgo', 'Medida', 'Verificación'], [
 ['Contraseñas robadas de la base', 'scrypt con sal aleatoria; nunca se guarda la contraseña', 'test_contrasenas_con_scrypt_y_sal'],
 ['Robo de sesión', 'Token aleatorio en cookie httpOnly y SameSite estricto; en la base solo su hash; caduca en 8 horas', 'test_entrar_marcar_y_salir'],
 ['Peticiones desde otros sitios', 'Cabecera propia X-SothiX en escrituras y CORS limitado a la interfaz local', 'test_mirar_es_libre_y_marcar_exige_sesion'],
 ['Adivinar contraseñas', 'Bloqueo tras 5 intentos fallidos en 15 minutos', 'test_limite_de_intentos'],
 ['Credenciales en el repositorio', 'Secretos solo en .env (ignorado por git)', 'test_secretos_fuera_de_git'],
 ['Escritura accidental en la base', 'Usuario SOTHIX_LECTOR solo de lectura y sin acceso a cuentas', 'test_lector_no_puede_escribir'],
 ['Entradas inválidas', 'Validación con Pydantic; error 422', 'test_api_resumen_y_candidatos'],
 ['Abuso del servicio externo', 'Concurrencia baja, pausa y espera creciente ante 429', 'test_reintenta_ante_429'],
 ['Ingestas en vivo repetidas', 'Candado, máximo 10 objetos y una ingesta por minuto; cabecera propia', 'test_ingesta_en_vivo_respeta_candado_y_espera'],
 ['Preguntas maliciosas o enormes', 'Longitud máxima de 500 caracteres, validación y consultas con parámetros; el agente no ejecuta lo que se le escribe', 'test_responde_citando_fuentes_y_guarda_la_traza'],
 ['Abuso de las fuentes de imágenes', 'Una consulta por segundo a SkyView y caché local', 'test_imagen_del_cielo_comprimida_y_en_cache']], clase='dic') }}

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
