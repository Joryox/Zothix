#!/usr/bin/env bash
cd "$(dirname "$0")/.."
for f in .run/api.pid .run/web.pid; do [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null; rm -f "$f"; done
pkill -f "vite --host 127.0.0.1" 2>/dev/null || true
echo "apagado (Oracle sigue encendido; para pararlo: docker stop oracle23c)"
