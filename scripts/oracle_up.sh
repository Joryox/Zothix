#!/usr/bin/env bash
# Enciende Oracle en la computadora (contenedor `oracle23c`) y espera a que esté "healthy".
# Si el contenedor no existe, lo crea con el servicio oracle de deploy/docker-compose.yml (el mismo del servidor).
# La primera vez baja la imagen (3.7 GB; 14 GB ya en disco), que trae la base vacía ya creada.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "Falta .env: corre primero  make env"; exit 1; }
command -v docker >/dev/null || { echo "Docker no está instalado o no está en el PATH"; exit 1; }
if docker inspect oracle23c >/dev/null 2>&1; then
  docker start oracle23c >/dev/null
else
  docker compose --env-file .env -f deploy/docker-compose.yml up -d oracle
fi
echo "Esperando a Oracle (de medio minuto a unos minutos, según la computadora)..."
for _ in $(seq 1 120); do
  estado=$(docker inspect -f '{{.State.Health.Status}}' oracle23c 2>/dev/null || echo "sin-contenedor")
  [ "$estado" = "healthy" ] && { echo "Oracle listo."; exit 0; }
  sleep 10
done
echo "Oracle no quedó listo a tiempo. Mira: docker logs oracle23c"; exit 1
