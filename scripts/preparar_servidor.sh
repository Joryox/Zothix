#!/usr/bin/env bash
# Corre EN el servidor (lo manda «scripts/desplegar.sh preparar» por ssh): deja lista una máquina Ubuntu 24.04 nueva.
# Uso: preparar_servidor.sh <repositorio> <rama> <dominio>. Se puede repetir: cada paso revisa si ya está hecho.
set -euo pipefail
REPO="$1" RAMA="$2" DOMINIO="$3"

# 1) Docker con Compose y BuildKit (paquetes de Ubuntu); el usuario puede usarlo sin sudo.
if ! command -v docker >/dev/null; then
  sudo apt-get update -q
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q docker.io docker-compose-v2 docker-buildx git
fi
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"

# 2) 2 GB de memoria de intercambio: un colchón por si Oracle, la API y una compilación coinciden.
if [ ! -f /swapfile ]; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile >/dev/null
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

# 3) El proyecto, desde GitHub (es público: no hace falta ninguna llave).
[ -d ~/sothix/.git ] || git clone -q --branch "$RAMA" "$REPO" ~/sothix
cd ~/sothix

# 4) El .env de este servidor, con contraseñas nuevas que solo existen aquí.
if [ ! -f .env ]; then
  scripts/gen_env.sh
  sed -i "s/^DOMINIO=.*/DOMINIO=$DOMINIO/" .env
fi
echo "Servidor preparado."
