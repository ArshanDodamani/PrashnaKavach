#!/usr/bin/env bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

PORT=${PORT:-8080}

echo "=========================================================="
echo "   PRASHNAKAVACH: Just-in-Time Question Paper Generation  "
echo "   KLS Gogte Institute of Technology, Belagavi (CSE)      "
echo "=========================================================="

echo "[1/2] Checking & Building React Frontend..."
cd "$DIR/frontend"
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi
npm run build

echo "[2/2] Checking Backend Dependencies & Starting Server on http://127.0.0.1:${PORT}..."
cd "$DIR/backend"
if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv
fi
if ! .venv/bin/python -c "import fastapi, uvicorn, ortools, spellchecker, reportlab, sqlalchemy, jwt, pyotp, cryptography" 2>/dev/null; then
    echo "Installing backend dependencies from requirements.txt..."
    .venv/bin/python -m ensurepip --upgrade >/dev/null 2>&1 || true
    .venv/bin/python -m pip install -r requirements.txt
fi
PYTHONPATH=. .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --reload
