#!/bin/bash
# Crea, si faltan, el usuario dueño de las tablas (SOTHIX) y el de solo lectura (SOTHIX_LECTOR).
#   En el servidor: lo corre el contenedor de Oracle cada vez que enciende, cuando la base ya está abierta (carpeta
#     /opt/oracle/scripts/startup). No está en la carpeta «setup» porque la imagen de Oracle ya trae la base creada y
#     entonces se salta esa carpeta.
#   En la computadora: lo manda scripts/db_init.sh (make db-init).
# Los nombres y las contraseñas llegan del .env por variables de entorno. Se puede repetir: si un usuario ya existe,
# no lo toca (tampoco su contraseña).
"$ORACLE_HOME"/bin/sqlplus -s / as sysdba <<SQL
set feedback off define off
alter session set container=${ORACLE_SERVICE:-FREEPDB1};
set serveroutput on
declare
  function existe(usuario varchar2) return boolean is
    n number;
  begin
    select count(*) into n from dba_users where username = upper(usuario);
    dbms_output.put_line('Usuario ' || usuario || case when n > 0 then ': ya existe.' else ': se crea ahora.' end);
    return n > 0;
  end;
begin
  if not existe('${SOTHIX_USUARIO}') then
    execute immediate 'create user ${SOTHIX_USUARIO} identified by "${SOTHIX_CLAVE}" default tablespace USERS quota unlimited on USERS';
    execute immediate 'grant create session, create table, create sequence, create view, create procedure to ${SOTHIX_USUARIO}';
  end if;
  if not existe('${LECTOR_USUARIO}') then
    execute immediate 'create user ${LECTOR_USUARIO} identified by "${LECTOR_CLAVE}" default tablespace USERS';
    execute immediate 'grant create session to ${LECTOR_USUARIO}';
  end if;
  -- La carpeta donde Oracle deja los respaldos (scripts/respaldo.sh).
  execute immediate 'grant read, write on directory DATA_PUMP_DIR to ${SOTHIX_USUARIO}';
end;
/
SQL
