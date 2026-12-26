#!/usr/bin/env bash
# Borra de Oracle lo que dejó la versión 5 (supernovas): 21 tablas de SQLAlchemy/Alembic y la de «Mira tu cielo», y
# las 3 filas viejas de django_migrations. Las 9 tablas de la versión 6 y las de Django NO se tocan.
#
# Antes de usarlo:
#   1. make respaldo          → deja ../Respaldos_Oracle/sothix_<fecha>.dmp (este script se niega sin un respaldo de hoy)
#   2. scripts/limpiar_v5.sh  → muestra lo que va a borrar y pide escribir BORRAR para confirmar
#
# Para volver a la versión 5: git checkout v5.0-entrega y restaurar el respaldo con impdp (instrucciones al inicio
# de scripts/respaldo.sh). No se puede deshacer de otra forma.
set -euo pipefail
cd "$(dirname "$0")/.."
CT="${ORACLE_CONTAINER:-oracle23c}"
set -a; . <(grep -E '^ORACLE_' .env); set +a

TABLAS_V5=(ALEMBIC_VERSION APP_USER ASTRO_OBJECT BAND BROKER_CLASSIFICATION CANDIDATE CLASS_LABEL DATASET_SPLIT
           DETECTION HUMAN_REVIEW INGEST_RUN LAB_OBSERVACION ML_MODEL OBSERVATION_PLAN OBSERVATORY PLAN_ITEM
           PREDICTION STAMP SURVEY SYSTEM_EVENT USER_SESSION)
MIGRACIONES_V5="'0001_initial', '0002_astroobject_candidate_chatturn_detection_humanreview_and_more', '0003_delete_chatturn'"

docker ps --format '{{.Names}}' | grep -qx "$CT" || { echo "El contenedor $CT no está encendido: docker start $CT"; exit 1; }
hoy=$(date +%Y%m%d)
if ! ls ../Respaldos_Oracle/*"$hoy"*.dmp >/dev/null 2>&1; then
  echo "No hay un respaldo de hoy en ../Respaldos_Oracle. Primero: make respaldo"; exit 1
fi

echo "Se borrarán estas tablas del esquema ${ORACLE_USER} (si existen):"
printf '  %s\n' "${TABLAS_V5[@]}"
echo "y las filas de django_migrations de sothix_web: ${MIGRACIONES_V5}"
read -r -p "Escribe BORRAR para continuar: " respuesta
[ "$respuesta" = "BORRAR" ] || { echo "Cancelado: no se borró nada."; exit 0; }

lista=$(printf "'%s'," "${TABLAS_V5[@]}"); lista=${lista%,}
docker exec -i "$CT" sqlplus -s "${ORACLE_USER}/${ORACLE_PASSWORD}@//localhost:1521/${ORACLE_SERVICE:-FREEPDB1}" <<SQL
whenever sqlerror exit failure
set serveroutput on feedback off
begin
  for t in (select table_name from user_tables where table_name in (${lista})) loop
    execute immediate 'drop table "' || t.table_name || '" cascade constraints purge';
    dbms_output.put_line('borrada: ' || t.table_name);
  end loop;
  delete from django_migrations where app = 'sothix_web' and name in (${MIGRACIONES_V5});
  dbms_output.put_line('filas viejas de django_migrations borradas: ' || sql%rowcount);
  commit;
end;
/
SQL
echo "Listo. Comprueba con: make coherencia"
