#!/usr/bin/env bash
# Regenera todo lo que se deriva del código y comprueba la coherencia. Uso: scripts/regenerar.sh [--capturas]
set -euo pipefail
cd "$(dirname "$0")/../backend"
export PYTHONPATH=.
PY=.venv/bin/python
[ "${1:-}" = "--capturas" ] && $PY -m docgen --capturas
$PY -W ignore -m docgen.diagramas > /dev/null   # primero: el ER se lee de la base real
$PY -W ignore -m docgen.pasos > /dev/null       # las imágenes de los 5 pasos de la foto de ejemplo
$PY -W ignore -m docgen --pruebas
$PY -W ignore -m docgen --solo-pdf
$PY -W ignore -m docgen --guia
$PY -W ignore -m docgen --entrega
$PY -m docgen.coherencia
