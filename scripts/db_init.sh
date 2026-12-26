#!/usr/bin/env bash
# Crea (si faltan) el usuario SOTHIX y el de solo lectura SOTHIX_LECTOR en el contenedor Oracle de la computadora, con
# el mismo script que usa el servidor. Las contraseñas pasan como variables de entorno: no se ven en la lista de procesos.
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
set -a; . <(grep -E '^ORACLE_' .env); set +a
export SOTHIX_USUARIO="$ORACLE_USER" SOTHIX_CLAVE="$ORACLE_PASSWORD"
export LECTOR_USUARIO="$ORACLE_READONLY_USER" LECTOR_CLAVE="$ORACLE_READONLY_PASSWORD"
docker exec -i -e SOTHIX_USUARIO -e SOTHIX_CLAVE -e LECTOR_USUARIO -e LECTOR_CLAVE -e ORACLE_SERVICE "$CT" \
  bash -s < deploy/oracle/01_usuarios.sh
