#!/usr/bin/env bash
# Consola SQL*Plus con el usuario de SOLO LECTURA (no puede cambiar nada). La contraseña se lee de .env.
#   scripts/sql.sh                              → consola interactiva con formato legible
#   scripts/sql.sh scripts/sql/navegacion.sql   → ejecuta un archivo de consultas y muestra los resultados
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
set -a; . <(grep -E '^ORACLE_' .env); set +a
CONEXION="${ORACLE_READONLY_USER}/${ORACLE_READONLY_PASSWORD}@//localhost:1521/${ORACLE_SERVICE:-FREEPDB1}"
FORMATO="SET LINESIZE 230 PAGESIZE 200 TAB OFF TRIMOUT ON LONG 20000 LONGCHUNKSIZE 20000 SQLBLANKLINES ON
SET SQLPROMPT 'sothix (lectura)> '
COLUMN oid FORMAT A20
COLUMN survey FORMAT A13
COLUMN modelo FORMAT A30
COLUMN tarea FORMAT A13
COLUMN clase_broker FORMAT A16
COLUMN mensaje FORMAT A100 WORD_WRAPPED
COLUMN pregunta FORMAT A60 WORD_WRAPPED
COLUMN resumen FORMAT A80 WORD_WRAPPED
COLUMN traza FORMAT A110
COLUMN observatorio FORMAT A62
COLUMN grupo FORMAT A40
COLUMN comentario FORMAT A40 WORD_WRAPPED
COLUMN elegido FORMAT A8
COLUMN papel FORMAT A11
COLUMN ultima_deteccion_utc FORMAT A20
COLUMN cuando_utc FORMAT A19
COLUMN inicio_utc FORMAT A16
COLUMN intencion FORMAT A16
COLUMN objeto FORMAT A20
COLUMN decision FORMAT A11
COLUMN tipo FORMAT A16
COLUMN particion FORMAT A9
COLUMN etiqueta FORMAT A16
COLUMN filtro FORMAT A6"
# UTF-8 para que los acentos lleguen y salgan bien; mensajes de Oracle en español
NLS=(-e NLS_LANG=SPANISH_MEXICO.AL32UTF8)
if ! docker ps --format '{{.Names}}' | grep -qx "$CT"; then
  echo "El contenedor $CT no está encendido: docker start $CT (espera a que diga healthy)"; exit 1
fi
if [ $# -eq 0 ]; then
  printf '%s\n' "$FORMATO" | docker exec -i "$CT" bash -c 'cat > /tmp/sothix_formato.sql'
  echo "Consola de solo lectura. Prueba: SELECT COUNT(*) FROM sothix.astro_object;   Salir: EXIT"
  exec docker exec -it "${NLS[@]}" "$CT" sqlplus -s -l "$CONEXION" @/tmp/sothix_formato.sql
else
  [ -f "$1" ] || { echo "No existe $1"; exit 1; }
  { printf '%s\nSET ECHO ON\n' "$FORMATO"; cat "$1"; printf '\nEXIT\n'; } | docker exec -i "${NLS[@]}" "$CT" sqlplus -s -l "$CONEXION"
fi
