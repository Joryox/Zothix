#!/bin/sh
# Lo que hace la API cada vez que arranca en el servidor (contenedor sothix_api):
#   1. espera a Oracle;  2. crea o actualiza las tablas (migraciones de Django);
#   3. si la base está vacía, carga el catálogo de estrellas y las fotos de entrenamiento;
#   4. carga las fichas nuevas o cambiadas, sin tocar lo que ya revisó una persona;
#   5. pone la cuenta de demostración;  6. abre la API con uvicorn.
# Los modelos entrenados no se entrenan aquí: se copian de la computadora con «scripts/desplegar.sh modelos», para
# que el servidor use exactamente el modelo medido en el documento. Mientras no haya uno, se usa la regla.
set -eu
cd /app/backend

echo "Esperando a Oracle..."
intentos=0
until error=$(python manage.py shell --no-imports -c "from django.db import connection; connection.ensure_connection()" 2>&1); do
  intentos=$((intentos + 1))
  if [ "$intentos" -ge 60 ]; then
    echo "No se pudo entrar a Oracle después de 10 minutos. Último error:"
    echo "$error" | tail -n 2
    exit 1
  fi
  sleep 10
done

python manage.py migrate --noinput

vacio=$(python manage.py shell --no-imports -c "from sothix_web import models as m
print('catalogo' if not m.Estrella.objects.exists() else '', 'fotos' if not m.FotoEntrenamiento.objects.exists() else '')")
case "$vacio" in *catalogo*) python manage.py cargar_catalogo ;; esac
case "$vacio" in *fotos*) python manage.py importar_fotos /app/fotos_entrenamiento/wikimedia --fuente wikimedia ;; esac
python manage.py cargar_fichas || echo "No se cargaron las fichas: se explica con los datos del catálogo."
if [ -n "${DEMO_PASSWORD:-}" ]; then python manage.py usuario_demo; fi

# --proxy-headers: la IP de cada visitante llega de Caddy (X-Forwarded-For); sin esto todos parecerían Caddy.
exec uvicorn sothix_web.asgi:application --lifespan off --host 0.0.0.0 --port 8000 \
  --proxy-headers --forwarded-allow-ips '*'
