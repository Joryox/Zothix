# Seguridad y privacidad

Este capítulo dice qué se protege y cómo: las fotografías y la ubicación de los usuarios, las cuentas del equipo y el servidor.

## Privacidad de los usuarios

- **La fotografía no se guarda.** Se recibe, se analiza en memoria y se descarta. En Oracle queda solo el resultado (números y nombres de estrellas).
- **El lugar exacto no sale del celular.** El navegador pide permiso para usar el GPS y redondea el lugar a 0.1° (unos 11 km) antes de enviarlo. Hace lo mismo con el que viene dentro de una foto JPEG. Se guarda solo si el usuario marca «Guardar el lugar aproximado», y no queda en los registros del servidor.
- **El video no sale del celular.** En «Apuntar», la cámara se enciende después de tocar «Empezar», sin sonido, y se apaga al salir. Al servidor solo llega la foto que el usuario decide tomar.
- **Las fotos de entrenamiento** se guardan reducidas a 1 024 píxeles y **sin sus metadatos**: se vuelven a codificar sin el EXIF, así que se borra el GPS.
- **No hay cuentas para los usuarios** ni rastreadores: analizar una foto no pide ningún dato personal.

## Cuentas del equipo

- Las contraseñas se guardan como huella con **scrypt**, un algoritmo pensado para ser lento de atacar incluso con tarjetas gráficas.
- **5 intentos fallidos en 15 minutos** bloquean esa cuenta desde esa dirección de internet hasta que pase ese tiempo (`backend/sothix/core/seguridad.py`).
- La sesión dura 8 horas y vive en una cookie `HttpOnly`, `SameSite=Lax` y, en el servidor, `Secure` (solo viaja por HTTPS).
- Las peticiones que cambian datos exigen la cabecera propia `X-SothiX`, que otra página no puede añadir sin permiso del navegador: así ninguna página ajena puede hacer peticiones en nombre del usuario (CSRF). El admin de Django usa además la protección CSRF propia de Django.
- El admin de Django no permite modificar el catálogo, ni crear análisis a mano.

## El servidor

- **HTTPS obligatorio** con un certificado de Let's Encrypt que Caddy obtiene y renueva solo. Caddy redirige `http://` a `https://` y envía la cabecera HSTS, que le pide al navegador usar siempre HTTPS.
- **Solo los puertos 80 y 443** están abiertos a internet; SSH (22) solo desde la IP del equipo. Oracle (1521) y la API (8000) no se ven desde fuera.
- **Los secretos** (contraseñas de Oracle, clave de Django) viven solo en el archivo `.env` del servidor. No están en git, ni en las imágenes de Docker (`.dockerignore` los excluye), ni en este documento.
- **La API corre sin privilegios:** el contenedor usa un usuario sin permisos de administrador (`sothix`, uid 10001).
- **Límite de tamaño:** Caddy rechaza peticiones de más de 16 MB; la API, fotos de más de 15 MB o de más de 60 millones de píxeles.
- **Límite de fotos:** como máximo 60 por minuto desde una misma dirección de internet (`backend/sothix/core/seguridad.py`). Al pasarse, responde con error 429 y pide esperar un minuto.
- **Dos usuarios de Oracle:** `SOTHIX`, dueño de las tablas, que usa la API; y `SOTHIX_LECTOR`, que solo puede leer, para consultar con DBeaver o SQL*Plus sin riesgo de borrar algo.
- **Respaldos:** `make respaldo-servidor` hace un respaldo de Oracle con Data Pump en el servidor y lo copia a la computadora del equipo; `scripts/restaurar.sh` regresa la base a ese respaldo. Se probó borrando y cambiando datos a propósito: al restaurar, todas las tablas quedaron como antes.

## Licencias de los datos

- Catálogo de estrellas y figuras de constelaciones: d3-celestial (BSD-3).
- Fotografías de entrenamiento y de ejemplo: Wikimedia Commons, cada una con su autor y su licencia (CC BY, CC BY-SA o dominio público) guardados en la tabla `foto_entrenamiento` y en `frontend/public/ejemplos/CREDITOS.md`.
- Fichas: los datos salen de páginas de la NASA y de NOIRLab. Cada ficha guarda su fuente.
- Planetas y Luna: astropy (BSD-3), sin conexión a internet.
- Norte verdadero: pygeomag (MIT), que trae el Modelo Magnético Mundial (WMM) y tampoco necesita internet.
- No se usa código de Stellarium (licencia GPL): se reprodujo su idea con datos abiertos.
