#!/usr/bin/env bash
# Administra el servidor de AWS desde tu computadora, por ssh. Lee deploy/servidor.env (ese archivo no va a git).
#   scripts/desplegar.sh preparar  → la primera vez: instala Docker en el servidor, baja el proyecto de GitHub,
#                                    crea su .env con contraseñas nuevas y lo enciende
#   scripts/desplegar.sh           → sube la última versión de la rama (git pull + docker compose up --build)
#   scripts/desplegar.sh modelos   → copia al servidor los modelos entrenados en tu computadora (no se reentrena allá)
#   scripts/desplegar.sh fichas    → trae del servidor las fichas que aprobó el equipo (a backend/sothix/setup/fichas.yaml)
#   scripts/desplegar.sh admin     → crea tu usuario del admin de Django en el servidor
#   scripts/desplegar.sh estado    → contenedores, disco libre, salud y las últimas líneas de la bitácora de la API
#   scripts/desplegar.sh respaldo  → respaldo de Oracle del servidor (Data Pump), copiado a ../Respaldos_Oracle
#   scripts/desplegar.sh tunel     → túnel SSH para DBeaver: localhost:15210 lleva al Oracle del servidor
set -euo pipefail
cd "$(dirname "$0")/.."
CONF=deploy/servidor.env
[ -f "$CONF" ] || { echo "Falta $CONF: cópialo de deploy/servidor.env.example y pon los datos de tu servidor."; exit 1; }
set -a; . "$CONF"; set +a
: "${SERVIDOR:?falta SERVIDOR en $CONF}" "${DOMINIO:?falta DOMINIO en $CONF}"
RAMA="${RAMA:-main}"
OPCIONES=(-o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30)
[ -n "${LLAVE:-}" ] && OPCIONES+=(-i "$LLAVE")
COMPOSE="docker compose --env-file .env -f deploy/docker-compose.yml"

en_servidor() { ssh "${OPCIONES[@]}" "$SERVIDOR" "cd ~/sothix && $1"; }

esperar() {
  echo "Esperando a que https://$DOMINIO responda (la primera vez la API crea las tablas y carga el catálogo y las fotos)..."
  for _ in $(seq 1 120); do
    if curl -fsS --max-time 10 "https://$DOMINIO/api/v1/salud" >/dev/null 2>&1; then
      echo "En línea: https://$DOMINIO"; return 0
    fi
    sleep 10
  done
  echo "No responde después de 20 minutos. Revisa: scripts/desplegar.sh estado"; return 1
}

subir() {
  echo "Subiendo la rama $RAMA a $SERVIDOR..."
  en_servidor "git fetch -q origin $RAMA && git checkout -q $RAMA && git merge -q --ff-only origin/$RAMA && git log --oneline -1"
  # La primera vez baja la imagen de Oracle (3.7 GB) y espera a que la base esté abierta antes de encender la API.
  en_servidor "$COMPOSE up -d --build --remove-orphans"
  esperar
  en_servidor "scripts/db_lector.sh"                  # SOTHIX_LECTOR también puede leer las tablas nuevas
  en_servidor "docker image prune -f >/dev/null" || true   # borra las imágenes viejas que dejó esta versión
}

preparar() {
  local repo
  repo=$(git remote get-url origin)
  case "$repo" in git@github.com:*) repo="https://github.com/${repo#git@github.com:}" ;; esac
  echo "Preparando $SERVIDOR: Docker, el proyecto ($repo, rama $RAMA) y su .env..."
  ssh "${OPCIONES[@]}" "$SERVIDOR" "bash -s -- '$repo' '$RAMA' '$DOMINIO'" < scripts/preparar_servidor.sh
  subir
}

modelos() {
  local zip
  zip=$(mktemp --suffix=.zip)
  trap "rm -f '$zip'" EXIT   # se borra al terminar, pase lo que pase
  (cd backend && .venv/bin/python manage.py exportar_modelos "$zip")
  ssh "${OPCIONES[@]}" "$SERVIDOR" "cd ~/sothix && $COMPOSE exec -T api python manage.py importar_modelos -" < "$zip"
}

fichas() {
  local nuevas destino=backend/sothix/setup/fichas.yaml
  nuevas=$(mktemp)
  trap "rm -f '$nuevas'" EXIT
  en_servidor "$COMPOSE exec -T api python manage.py exportar_fichas --pantalla" > "$nuevas"
  grep -q '^fichas:$' "$nuevas" || { echo "El servidor no contestó con las fichas."; exit 1; }
  cat "$nuevas" > "$destino"
  echo "Fichas aprobadas: $(grep -c 'aprobada: true' "$destino") de $(grep -c '^- clave:' "$destino"). Se guardaron en $destino."
}

admin() { ssh -t "${OPCIONES[@]}" "$SERVIDOR" "cd ~/sothix && $COMPOSE exec api python manage.py createsuperuser"; }

estado() {
  en_servidor "$COMPOSE ps && echo && df -h --output=size,used,avail,pcent / && echo && $COMPOSE logs --tail 20 api"
  echo
  curl -fsS --max-time 10 "https://$DOMINIO/api/v1/salud/detalle" && echo || echo "https://$DOMINIO no responde"
}

respaldo() {
  local destino=../Respaldos_Oracle ultimo nombre
  en_servidor "scripts/respaldo.sh ~/respaldos"
  ultimo=$(en_servidor "ls -t ~/respaldos/*.dmp | head -1")
  nombre="servidor_$(basename "${ultimo%.dmp}")"
  mkdir -p "$destino"
  scp -q "${OPCIONES[@]}" "$SERVIDOR:$ultimo" "$destino/$nombre.dmp"
  scp -q "${OPCIONES[@]}" "$SERVIDOR:${ultimo%.dmp}.log" "$destino/$nombre.log"
  echo "Respaldo del servidor: $destino/$nombre.dmp"
}

tunel() {
  echo "Túnel abierto mientras esta terminal siga así (Ctrl+C lo cierra)."
  echo "En DBeaver: Oracle, host localhost, puerto 15210, servicio FREEPDB1, usuario SOTHIX_LECTOR."
  echo "Su contraseña está en el .env del servidor (ORACLE_READONLY_PASSWORD); nunca la copies al repositorio."
  ssh "${OPCIONES[@]}" -N -L 15210:127.0.0.1:1521 "$SERVIDOR"
}

case "${1:-subir}" in
  preparar) preparar ;;
  subir) subir ;;
  modelos) modelos ;;
  fichas) fichas ;;
  admin) admin ;;
  estado) estado ;;
  respaldo) respaldo ;;
  tunel) tunel ;;
  *) sed -n '2,11p' "$0"; exit 1 ;;
esac
