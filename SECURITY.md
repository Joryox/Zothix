# Seguridad

- **Secretos:** todas las contraseñas viven en `.env`, generado con `make env` e ignorado por git. En el servidor de AWS hay otro `.env`, con contraseñas propias, que solo existe en esa máquina. `deploy/servidor.env` (también fuera de git) guarda en la computadora la dirección del servidor y la ruta de la llave SSH. `.env.example` y `deploy/servidor.env.example` solo traen los nombres de las variables.
- **Puertos del servidor:** el firewall de AWS abre 80 y 443 para todos y 22 solo desde la IP de quien administra. Oracle (1521) y la API (8000) no salen a internet: Oracle escucha solo en `127.0.0.1` y la API solo dentro de la red de Docker. DBeaver entra por túnel SSH (`scripts/desplegar.sh tunel`).
- **HTTPS:** Caddy obtiene el certificado de Let's Encrypt, redirige HTTP a HTTPS y agrega `Strict-Transport-Security`, `X-Content-Type-Options` y `Referrer-Policy`.
- **Base de datos:** la API usa el esquema `SOTHIX`. Para explorar existe `SOTHIX_LECTOR`, que solo puede leer y no ve las cuentas ni las sesiones (`auth_*`, `django_session`).
- **Escrituras:** toda petición que cambia algo exige la cabecera `X-SothiX: 1` (403 sin ella). Un formulario de otro dominio no puede enviarla, y así se evita la falsificación de peticiones. Subir y marcar fotos de entrenamiento exige además una sesión: la cookie httpOnly de Django, contraseñas con scrypt y bloqueo de 15 minutos después de 5 intentos fallidos.
- **Fotos que se analizan:** como máximo 15 MB (Caddy corta en 16 MB), solo JPEG, PNG o WebP. Se analizan en memoria y **nunca se guardan**. El lugar se guarda solo si se marca «Guardar el lugar aproximado», redondeado a 0.1° (unos 11 km).
- **Fotos de entrenamiento:** se vuelven a guardar como JPEG sin EXIF, así que no conservan el GPS del celular.
- **Admin de Django** (`/api/admin/`): el catálogo y los resultados son de solo lectura; cada persona crea su propio usuario con `make admin` (o `scripts/desplegar.sh admin` en el servidor).

¿Encontraste un problema? Avisa al equipo directamente o con un *issue* privado; no publiques detalles ni credenciales.
