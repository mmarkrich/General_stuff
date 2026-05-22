#!/usr/bin/env bash
# Start the HECO Procurement Portal (backend + frontend) for local development.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- Backend (FastAPI on :8000) ---
cd "$ROOT/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  ./.venv/bin/pip install -q -r requirements.txt
fi
./.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# --- Frontend (Vite on :5173, proxies /api -> :8000) ---
cd "$ROOT/frontend"
if [ ! -d node_modules ]; then
  npm install
fi
npm run dev &
FRONTEND_PID=$!

echo ""
echo "  HECO Procurement Portal"
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000  (docs at /docs)"
echo "  Ctrl+C to stop."
echo ""

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true" EXIT
wait
