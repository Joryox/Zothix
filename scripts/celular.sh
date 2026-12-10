#!/usr/bin/env bash
# SothiX en tu celular «como desplegado»: compila la interfaz, la sirve con «vite preview» y la publica por un
# túnel temporal de Cloudflare (https://….trycloudflare.com, sin cuenta). El https hace falta para que el celular
# dé la cámara, la brújula y el GPS. Solo sale la API pública (/api/v1); el admin de Django no.
# Uso: make api (en otra terminal) y luego make celular. Ctrl+C lo apaga todo.
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
API="${SOTHIX_API:-http://127.0.0.1:8000}"
PUERTO=4173
CF_VERSION="2026.11.2"   # versión fija de cloudflared (no se actualiza sola)
CF_BIN="$HOME/.local/bin/cloudflared"

# 1. La API tiene que estar encendida.
if ! curl -fs -m 5 "$API/api/v1/salud" >/dev/null; then
  echo "La API no responde en $API. Enciéndela en otra terminal con «make api» y vuelve a intentar." >&2
  exit 1
fi

# 2. cloudflared: el que ya tengas o, si no, el binario oficial de esa versión, verificado con su SHA-256.
CF="$(command -v cloudflared || true)"
if [ -z "$CF" ] && [ -x "$CF_BIN" ]; then CF="$CF_BIN"; fi
if [ -z "$CF" ]; then
  if [ "$(uname -s)-$(uname -m)" != "Linux-x86_64" ]; then
    echo "Solo sé descargar cloudflared para Linux de 64 bits. Instálalo a mano: https://github.com/cloudflare/cloudflared/releases" >&2
    exit 1
  fi
  echo "Descargando cloudflared $CF_VERSION (binario oficial de Cloudflare en GitHub)…"
  # El SHA-256 publicado está en las notas del release («cloudflared-linux-amd64: <64 hexadecimales>»).
  ESPERADO="$(curl -fsSL -m 30 "https://api.github.com/repos/cloudflare/cloudflared/releases/tags/$CF_VERSION" \
    | grep -oE 'cloudflared-linux-amd64: *[0-9a-f]{64}' | grep -oE '[0-9a-f]{64}' | head -n 1 || true)"
  if [ -z "$ESPERADO" ]; then
    echo "No encontré el SHA-256 de cloudflared-linux-amd64 en las notas del release $CF_VERSION; no lo instalo." >&2
    exit 1
  fi
  DESCARGA="$(mktemp)"
  curl -fsSL -m 300 -o "$DESCARGA" "https://github.com/cloudflare/cloudflared/releases/download/$CF_VERSION/cloudflared-linux-amd64"
  OBTENIDO="$(sha256sum "$DESCARGA" | cut -d ' ' -f 1)"
  if [ "$OBTENIDO" != "$ESPERADO" ]; then
    rm -f "$DESCARGA"
    echo "El SHA-256 de la descarga ($OBTENIDO) no coincide con el publicado ($ESPERADO); la borré." >&2
    exit 1
  fi
  mkdir -p "$(dirname "$CF_BIN")"
  chmod +x "$DESCARGA"
  mv "$DESCARGA" "$CF_BIN"
  CF="$CF_BIN"
  echo "cloudflared verificado e instalado en $CF_BIN"
fi

# 3. Compila la interfaz (lo mismo que se desplegaría).
cd "$RAIZ/frontend"
npm run build

# Al salir (o con Ctrl+C) se apagan preview y cloudflared y se borra el registro temporal.
REGISTRO="$(mktemp)"
PIDS=()
apagar() {
  if [ "${#PIDS[@]}" -gt 0 ]; then kill "${PIDS[@]}" 2>/dev/null || true; fi
  rm -f "$REGISTRO"
}
trap apagar EXIT
trap 'echo; echo "Apagando…"; exit 0' INT TERM

# 4. Sirve lo compilado. SOTHIX_TUNEL=1: vite.config.ts reenvía solo /api/v1 a la API.
SOTHIX_TUNEL=1 SOTHIX_API="$API" ./node_modules/.bin/vite preview --host 127.0.0.1 --port "$PUERTO" --strictPort &
PIDS+=($!)

# 5. El túnel: cloudflared imprime la dirección pública en su salida; se espera hasta 60 s.
"$CF" tunnel --no-autoupdate --url "http://127.0.0.1:$PUERTO" >"$REGISTRO" 2>&1 &
PIDS+=($!)
URL=""
for _ in $(seq 60); do
  URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$REGISTRO" | head -n 1 || true)"
  [ -n "$URL" ] && break
  sleep 1
done
if [ -z "$URL" ]; then
  echo "cloudflared no dio una dirección en 60 s. Esto dijo:" >&2
  cat "$REGISTRO" >&2
  exit 1
fi

# 6. La dirección y su QR para abrirla con la cámara del celular.
echo
echo "SothiX en tu celular: $URL"
node -e 'require("qrcode-terminal").generate(process.argv[1], { small: true })' "$URL"
echo "Mientras esto esté encendido, quien tenga el enlace puede abrir SothiX. Ctrl+C lo apaga."
wait
