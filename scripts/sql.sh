#!/usr/bin/env bash
# Consola SQL*Plus con el usuario de SOLO LECTURA (no puede cambiar nada). La contraseña se lee de .env.
#   scripts/sql.sh                              → consola interactiva con formato legible
#   scripts/sql.sh scripts/sql/consultas.sql    → las consultas guiadas (catálogo, análisis, aprendizaje)
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
set -a; . <(grep -E '^ORACLE_' .env); set +a
CONEXION="${ORACLE_READONLY_USER}/${ORACLE_READONLY_PASSWORD}@//localhost:1521/${ORACLE_SERVICE:-FREEPDB1}"
FORMATO="SET LINESIZE 230 PAGESIZE 200 TAB OFF TRIMOUT ON LONG 20000 LONGCHUNKSIZE 20000 SQLBLANKLINES ON
SET SQLPROMPT 'sothix (lectura)> '
COLUMN nombre FORMAT A22
COLUMN nombre_latin FORMAT A22
COLUMN abreviatura FORMAT A5
COLUMN abreviatura_c FORMAT A5
COLUMN constelacion FORMAT A22
COLUMN designacion FORMAT A12
COLUMN archivo FORMAT A34
COLUMN autor FORMAT A28 TRUNCATED
COLUMN licencia FORMAT A14
COLUMN fuente FORMAT A10
COLUMN escena FORMAT A10
COLUMN conjunto FORMAT A13
COLUMN clase FORMAT A6
COLUMN tipo FORMAT A20
COLUMN modo FORMAT A24
COLUMN calidad FORMAT A11
COLUMN origen FORMAT A10
COLUMN modelo FORMAT A28
COLUMN creado FORMAT A19
COLUMN tabla FORMAT A26
COLUMN columna FORMAT A24"
# UTF-8 para que los acentos lleguen y salgan bien; mensajes de Oracle en español
NLS=(-e NLS_LANG=SPANISH_MEXICO.AL32UTF8)
if ! docker ps --format '{{.Names}}' | grep -qx "$CT"; then
  echo "El contenedor $CT no está encendido: docker start $CT (espera a que diga healthy)"; exit 1
fi
if [ $# -eq 0 ]; then
  printf '%s\n' "$FORMATO" | docker exec -i "$CT" bash -c 'cat > /tmp/sothix_formato.sql'
  echo "Consola de solo lectura. Prueba: SELECT COUNT(*) FROM sothix.estrella;   Salir: EXIT"
  exec docker exec -it "${NLS[@]}" "$CT" sqlplus -s -l "$CONEXION" @/tmp/sothix_formato.sql
else
  [ -f "$1" ] || { echo "No existe $1"; exit 1; }
  { printf '%s\nSET ECHO ON\n' "$FORMATO"; cat "$1"; printf '\nEXIT\n'; } | docker exec -i "${NLS[@]}" "$CT" sqlplus -s -l "$CONEXION"
fi
