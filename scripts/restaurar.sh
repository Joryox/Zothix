#!/usr/bin/env bash
# Regresa la base (el esquema SOTHIX) a como estaba en un respaldo de scripts/respaldo.sh, con Oracle Data Pump (impdp).
# Uso: scripts/restaurar.sh ../Respaldos_Oracle/sothix_<fecha>.dmp
# REEMPLAZA todas las tablas que hay ahora. Por eso pide escribir RESTAURAR y, antes de tocar nada, guarda un respaldo
# de lo que hay. Apaga la API mientras tanto y enciéndela al terminar: guarda en memoria el catálogo y el modelo.
set -euo pipefail
[ -f "${1:-}" ] || { echo "Uso: scripts/restaurar.sh <archivo.dmp> (los respaldos están en ../Respaldos_Oracle)"; exit 1; }
ORIGEN=$(realpath "$1")
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
[ -f .env ] || { echo "Falta .env"; exit 1; }
set -a; . <(grep -E '^ORACLE_(USER|PASSWORD|SERVICE)=' .env); set +a
CONEXION="${ORACLE_USER}/${ORACLE_PASSWORD}@//localhost:1521/${ORACLE_SERVICE}"
# La contraseña va por la entrada estándar: así no se ve en la lista de procesos.
consulta() { printf 'connect %s\nset heading off feedback off pagesize 0\nwhenever sqlerror exit failure\n%s\n' "$CONEXION" "$1" \
             | docker exec -i "$CT" sqlplus -s /nolog; }

echo "Se van a reemplazar TODAS las tablas de ${ORACLE_USER} (contenedor $CT) con las de $(basename "$ORIGEN")."
read -r -p "Escribe RESTAURAR para continuar: " respuesta
[ "$respuesta" = "RESTAURAR" ] || { echo "Cancelado: no se cambió nada."; exit 0; }

echo "1/4 Respaldo de lo que hay ahora, por si acaso..."
scripts/respaldo.sh "$(dirname "$ORIGEN")" | tail -n 1

echo "2/4 Copia del archivo al contenedor..."
RUTA=$(consulta "select directory_path from all_directories where directory_name = 'DATA_PUMP_DIR';" | tr -d '[:space:]')
NOMBRE="restaurar_$(date +%Y%m%d_%H%M%S)"
trap 'docker exec "$CT" rm -f "$RUTA/$NOMBRE.dmp" "$RUTA/$NOMBRE.log" "/tmp/$NOMBRE.par" >/dev/null 2>&1 || true' EXIT
docker exec -i "$CT" bash -c "umask 077; cat > $RUTA/$NOMBRE.dmp" < "$ORIGEN"

echo "3/4 Borra las tablas actuales e importa las del respaldo..."
consulta "begin
  for t in (select table_name from user_tables) loop
    execute immediate 'drop table \"' || t.table_name || '\" cascade constraints purge';
  end loop;
  for s in (select sequence_name from user_sequences where sequence_name not like 'ISEQ\$\$%') loop
    execute immediate 'drop sequence \"' || s.sequence_name || '\"';
  end loop;
end;
/"
printf 'userid="%s"\nschemas=%s\ndirectory=DATA_PUMP_DIR\ndumpfile=%s.dmp\nlogfile=%s.log\n' \
  "$CONEXION" "$ORACLE_USER" "$NOMBRE" "$NOMBRE" | docker exec -i "$CT" bash -c "umask 077; cat > /tmp/$NOMBRE.par"
docker exec "$CT" impdp parfile="/tmp/$NOMBRE.par"

echo "4/4 Permisos del usuario de solo lectura..."
scripts/db_lector.sh
echo "Base restaurada. Si el respaldo es de una versión anterior del sistema, sigue: make migrate"
