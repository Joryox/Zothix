# Seguridad

- **Secretos:** todas las contraseñas viven en `.env` (generado con `make env`, ignorado por git). `.env.example` solo trae nombres de variables.
- **Base de datos:** la API usa el esquema `SOTHIX`; para explorar existe `SOTHIX_LECTOR`, que solo puede leer y no ve cuentas ni sesiones.
- **Escrituras:** toda petición que cambia algo exige la cabecera `X-SothiX: 1` (403 sin ella); marcar candidatos exige sesión (cookie httpOnly, contraseñas con scrypt y límite de intentos).
- **Fotos de «Mira tu cielo»:** máximo 5 MB, solo JPEG, PNG o WEBP; se analizan en memoria y nunca se guardan. La ubicación se redondea a ~1 km y solo se guarda con consentimiento.
- **Admin de Django:** de solo lectura; cada persona crea su usuario con `make admin`.

¿Encontraste un problema? Avisa por un *issue* privado o directamente al equipo; no publiques detalles ni credenciales.
