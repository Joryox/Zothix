#!/bin/bash
# Lo corre el contenedor de Oracle una sola vez, justo después de crear la base (carpeta /opt/oracle/scripts/setup):
# crea el usuario dueño de las tablas (SOTHIX) y el de solo lectura (SOTHIX_LECTOR), igual que scripts/db_init.sh en
# la computadora. Los nombres y contraseñas llegan del .env del servidor a través de docker-compose.yml.
"$ORACLE_HOME"/bin/sqlplus -s / as sysdba <<SQL
whenever sqlerror continue
alter session set container=FREEPDB1;
create user ${SOTHIX_USUARIO} identified by "${SOTHIX_CLAVE}" default tablespace USERS quota unlimited on USERS;
grant create session, create table, create sequence, create view, create procedure to ${SOTHIX_USUARIO};
create user ${LECTOR_USUARIO} identified by "${LECTOR_CLAVE}" default tablespace USERS;
grant create session to ${LECTOR_USUARIO};
SQL
echo "Usuarios ${SOTHIX_USUARIO} y ${LECTOR_USUARIO} listos."
