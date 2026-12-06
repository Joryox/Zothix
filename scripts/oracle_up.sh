#!/usr/bin/env bash
# Crea (si falta) y enciende el contenedor Oracle `oracle23c`, y espera a que esté "healthy".
# La primera vez baja la imagen (varios GB) y tarda unos minutos en inicializar la base.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "Falta .env: corre primero  make env"; exit 1; }
command -v docker >/dev/null || { echo "Docker no está instalado o no está en el PATH"; exit 1; }
docker compose --env-file .env -f infra/docker-compose.yml up -d
echo "Esperando a Oracle (la primera vez puede tardar 3-10 minutos)..."
for _ in $(seq 1 120); do
  estado=$(docker inspect -f '{{.State.Health.Status}}' oracle23c 2>/dev/null || echo "sin-contenedor")
  [ "$estado" = "healthy" ] && { echo "Oracle listo."; exit 0; }
  sleep 10
done
echo "Oracle no quedó listo a tiempo. Mira: docker logs oracle23c"; exit 1
