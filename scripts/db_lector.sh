#!/usr/bin/env bash
# Da SELECT al usuario de solo lectura sobre todas las tablas de SOTHIX (se ejecuta tras migrar).
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
set -a; . <(grep -E '^ORACLE_' .env); set +a
docker exec -i "$CT" sqlplus -s / as sysdba <<SQL
whenever sqlerror exit failure
alter session set container=${ORACLE_SERVICE};
begin
  for t in (select table_name from dba_tables where owner = '${ORACLE_USER}') loop
    execute immediate 'grant select on ${ORACLE_USER}.' || t.table_name || ' to ${ORACLE_READONLY_USER}';
  end loop;
  for s in (select table_name from dba_tables where owner = '${ORACLE_USER}') loop
    begin execute immediate 'create or replace synonym ${ORACLE_READONLY_USER}.' || s.table_name || ' for ${ORACLE_USER}.' || s.table_name;
    exception when others then null; end;
  end loop;
end;
/
SQL
echo "permisos de lectura listos"
