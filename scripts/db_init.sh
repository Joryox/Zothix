#!/usr/bin/env bash
# Crea (si faltan) el usuario SOTHIX y el de solo lectura SOTHIX_LECTOR en el contenedor Oracle.
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
set -a; . <(grep -E '^ORACLE_' .env); set +a
docker exec -i "$CT" sqlplus -s / as sysdba <<SQL
whenever sqlerror continue
alter session set container=${ORACLE_SERVICE};
create user ${ORACLE_USER} identified by "${ORACLE_PASSWORD}" default tablespace USERS quota unlimited on USERS;
grant create session, create table, create sequence, create view, create procedure to ${ORACLE_USER};
create user ${ORACLE_READONLY_USER} identified by "${ORACLE_READONLY_PASSWORD}" default tablespace USERS;
grant create session to ${ORACLE_READONLY_USER};
SQL
echo "usuarios Oracle listos"
