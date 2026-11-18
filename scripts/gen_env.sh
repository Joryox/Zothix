#!/usr/bin/env bash
# Crea .env con contraseñas aleatorias a partir de .env.example (no sobrescribe).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] && { echo ".env ya existe"; exit 0; }
cp .env.example .env
while grep -q '__GENERAR__' .env; do
  p=$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24)
  sed -i "0,/__GENERAR__/s//$p/" .env
done
chmod 600 .env
echo ".env creado"
