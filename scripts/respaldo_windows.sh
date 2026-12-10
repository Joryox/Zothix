#!/usr/bin/env bash
# Copia a la partición de Windows el PDF, la guía, la carpeta de entrega y un zip del proyecto (sin dependencias).
set -euo pipefail
cd "$(dirname "$0")/.."
W=/media/jorge/FC729176729135FC/Respaldo_SothiX
V="${1:-v3}"
mkdir -p "$W"
cp -a Entrega_SothiX/Documentacion_SothiX.pdf "$W/Documentacion_SothiX_$V.pdf"
cp -a guia_personal/Guia_Personal_SothiX.pdf "$W/Guia_Personal_SothiX_$V.pdf"
rm -rf "$W/Entrega_SothiX_$V" && cp -a Entrega_SothiX "$W/Entrega_SothiX_$V"
git archive --format=zip -o "$W/SothiX_${V}_codigo.zip" HEAD
ls -la "$W" | tail -n +2 | awk '{print $5, $9}'
