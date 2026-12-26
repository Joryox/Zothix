#!/usr/bin/env bash
# Da SELECT al usuario de solo lectura sobre todas las tablas de SOTHIX (se ejecuta tras migrar).
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
set -a; . <(grep -E '^ORACLE_' .env); set +a
docker exec -i "$CT" sqlplus -s / as sysdba <<SQL
whenever sqlerror exit failure
set feedback off
alter session set container=${ORACLE_SERVICE};
begin
  for t in (select table_name from dba_tables where owner = '${ORACLE_USER}'
            and not (table_name in ('APP_USER', 'USER_SESSION', 'DJANGO_SESSION') or table_name like 'AUTH\_%' escape '\')) loop
    execute immediate 'grant select on ${ORACLE_USER}.' || t.table_name || ' to ${ORACLE_READONLY_USER}';
  end loop;
  -- Las cuentas y sesiones (de la app y del admin de Django) no se exponen al usuario de lectura (aunque solo guarden hashes).
  for t in (select table_name from dba_tables where owner = '${ORACLE_USER}'
            and (table_name in ('APP_USER', 'USER_SESSION', 'DJANGO_SESSION') or table_name like 'AUTH\_%' escape '\')) loop
    begin execute immediate 'revoke select on ${ORACLE_USER}.' || t.table_name || ' from ${ORACLE_READONLY_USER}';
    exception when others then null; end;
  end loop;
  for s in (select table_name from dba_tables where owner = '${ORACLE_USER}'
            and not (table_name in ('APP_USER', 'USER_SESSION', 'DJANGO_SESSION') or table_name like 'AUTH\_%' escape '\')) loop
    begin execute immediate 'create or replace synonym ${ORACLE_READONLY_USER}.' || s.table_name || ' for ${ORACLE_USER}.' || s.table_name;
    exception when others then null; end;
  end loop;
end;
/
SQL
echo "Permisos de lectura de ${ORACLE_READONLY_USER} listos."
