#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .run
export PATH="$HOME/.local/bin:$PATH"
docker start oracle23c >/dev/null 2>&1 || true
# el «&» manda a segundo plano el «cd … && …» completo; el pid se escribe desde la raíz del proyecto
(cd backend && setsid nohup uv run --no-sync uvicorn sothix_web.asgi:application --lifespan off --host 127.0.0.1 --port 8000 > ../.run/api.log 2>&1 < /dev/null & echo $! > .run/api.pid)
(cd frontend && setsid nohup npm run dev > ../.run/web.log 2>&1 < /dev/null & echo $! > .run/web.pid)
sleep 4
echo "Interfaz:  http://127.0.0.1:5173"
echo "API (doc): http://127.0.0.1:8000/api/docs"
echo "Apagar:    scripts/apagar.sh"
