#!/usr/bin/env bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

PORT=${PORT:-8080}

echo "=========================================================="
echo "   PRASHNAKAVACH: Just-in-Time Question Paper Generation  "
echo "   KLS Gogte Institute of Technology, Belagavi (CSE)      "
echo "=========================================================="

echo "[1/2] Building React Frontend..."
cd "$DIR/frontend"
npm run build

echo "[2/2] Starting PrashnaKavach Core Server on http://127.0.0.1:${PORT}..."
cd "$DIR/backend"
PYTHONPATH=. .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --reload
