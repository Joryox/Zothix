# Guía de despliegue (no realizado)

`infra/docker-compose.prod.yml` define Oracle, la API y el sitio estático.

## Lo que haría falta
1. **Dominio** apuntando al servidor.
2. **Servidor** con Docker y al menos 16 GB de disco (la imagen de Oracle pesa unos 14 GB).
3. **HTTPS**: un proxy inverso (Caddy o Nginx) con certificado, delante del servicio `web`.
4. **`.env` de producción** con contraseñas nuevas; no reutilizar las de desarrollo.
5. **Oracle** sin puerto publicado al exterior (en el compose de producción solo se expone a la red interna).
6. Programar la ingesta (`make ingest`) y el reentrenamiento (`make entrenar candidatos`).
7. Respaldo periódico del volumen de Oracle.

## Pasos
```
docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
docker compose -f infra/docker-compose.prod.yml exec api uv run --no-sync alembic upgrade head
```
Nada de esto se ejecutó durante el proyecto.
