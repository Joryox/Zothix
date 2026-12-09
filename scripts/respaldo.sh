#!/usr/bin/env bash
# Respaldo completo del esquema SOTHIX con Oracle Data Pump (expdp), por si se cae el servidor o el disco.
# Corre DENTRO del contenedor oracle23c, escribe en DATA_PUMP_DIR y copia el .dmp y su bitácora a
# ../Respaldos_Oracle (fuera del repositorio). Uso: scripts/respaldo.sh [carpeta_destino]
# Restaurar: docker cp <archivo>.dmp oracle23c:<ruta de DATA_PUMP_DIR>/ y luego, dentro del contenedor,
#   impdp <usuario>@//localhost:1521/FREEPDB1 schemas=SOTHIX directory=DATA_PUMP_DIR dumpfile=<archivo>.dmp
# La contraseña nunca va en la línea de comandos (se vería en `ps`): va en un archivo de parámetros
# temporal, legible solo por su dueño, que se borra al terminar.
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
DESTINO="${1:-../Respaldos_Oracle}"
[ -f .env ] || { echo "Falta .env"; exit 1; }
set -a; . <(grep -E '^ORACLE_(USER|PASSWORD|SERVICE)=' .env); set +a
docker inspect -f '{{.State.Running}}' "$CT" 2>/dev/null | grep -q true || { echo "El contenedor $CT no está corriendo (make oracle-up)"; exit 1; }

SELLO=$(date +%Y%m%d_%H%M%S)
ARCHIVO="sothix_${SELLO}"
PAR="/tmp/${ARCHIVO}.par"
CONEXION="${ORACLE_USER}/${ORACLE_PASSWORD}@//localhost:1521/${ORACLE_SERVICE}"
trap 'docker exec "$CT" rm -f "$PAR" >/dev/null 2>&1 || true' EXIT

# 1) Archivo de parámetros con las credenciales, escrito por la entrada estándar (no aparece en `ps`).
printf 'userid="%s"\nschemas=%s\ndirectory=DATA_PUMP_DIR\ndumpfile=%s.dmp\nlogfile=%s.log\n' \
  "$CONEXION" "$ORACLE_USER" "$ARCHIVO" "$ARCHIVO" | docker exec -i "$CT" bash -c "umask 077; cat > $PAR"

# 2) Exportación.
echo "Exportando el esquema ${ORACLE_USER} (Data Pump)..."
docker exec "$CT" expdp parfile="$PAR"

# 3) Dónde quedó: se pregunta a Oracle la ruta real de DATA_PUMP_DIR (en la PDB es una subcarpeta con su
#    identificador). sqlplus /nolog + «connect» por la entrada estándar: la contraseña tampoco va en `ps`.
RUTA=$(printf 'connect %s\nset heading off feedback off pagesize 0 verify off\nselect directory_path from all_directories where directory_name = %s;\nexit\n' \
         "$CONEXION" "'DATA_PUMP_DIR'" | docker exec -i "$CT" sqlplus -s /nolog | tr -d '[:space:]')
[ -n "$RUTA" ] || { echo "No se pudo leer la ruta de DATA_PUMP_DIR"; exit 1; }

# 4) Copia fuera del contenedor (y del repositorio).
mkdir -p "$DESTINO"
docker cp "$CT:$RUTA/$ARCHIVO.dmp" "$DESTINO/"
docker cp "$CT:$RUTA/$ARCHIVO.log" "$DESTINO/"
docker exec "$CT" rm -f "$RUTA/$ARCHIVO.dmp" "$RUTA/$ARCHIVO.log"  # no llenar el disco del contenedor
echo "Respaldo listo: $DESTINO/$ARCHIVO.dmp ($(du -h "$DESTINO/$ARCHIVO.dmp" | cut -f1))"
