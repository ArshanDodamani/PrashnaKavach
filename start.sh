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

echo "[2/3] Checking & Starting Local OCR Sidecar (127.0.0.1:8090)..."
cd "$DIR"
OCR_PID=""
cleanup() {
    if [ -n "$OCR_PID" ] && kill -0 "$OCR_PID" 2>/dev/null; then
        echo "Stopping OCR sidecar (PID $OCR_PID)..."
        kill "$OCR_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

if [ ! -x "$DIR/.venv-ocr/bin/uvicorn" ]; then
    OCR_PY=$(command -v python3.11 || command -v python3.12 || command -v python3)
    echo "Setting up .venv-ocr using $OCR_PY..."
    if "$OCR_PY" -m venv "$DIR/.venv-ocr" 2>/dev/null; then
        "$DIR/.venv-ocr/bin/python" -m ensurepip --upgrade >/dev/null 2>&1 || true
        if ! "$DIR/.venv-ocr/bin/python" -m pip install --default-timeout=300 --retries 5 -r "$DIR/ocr_service/requirements-ocr.txt"; then
            echo "WARNING: Failed to install OCR requirements (Python 3.11 recommended). OCR sidecar will be offline."
        fi
    else
        echo "WARNING: Could not create .venv-ocr. OCR sidecar will be offline."
    fi
fi

if [ -x "$DIR/.venv-ocr/bin/uvicorn" ]; then
    if "$DIR/.venv-ocr/bin/python" -c "import socket; s=socket.socket(); s.settimeout(0.3); s.connect(('127.0.0.1', 8090)); s.close()" 2>/dev/null; then
        echo "OCR sidecar already listening on http://127.0.0.1:8090 (skipping duplicate launch)."
    else
        "$DIR/.venv-ocr/bin/uvicorn" ocr_service.app:app --host 127.0.0.1 --port 8090 >/tmp/prashnakavach-ocr.log 2>&1 &
        OCR_PID=$!
        echo "Started OCR sidecar (PID $OCR_PID) at http://127.0.0.1:8090/health"
    fi
fi

echo "[3/3] Checking Backend Dependencies & Starting Server on http://127.0.0.1:${PORT}..."
cd "$DIR/backend"
if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv
fi
if ! .venv/bin/python -c "import fastapi, uvicorn, ortools, spellchecker, reportlab, sqlalchemy, jwt, pyotp, cryptography, httpx" 2>/dev/null; then
    echo "Installing backend dependencies from requirements.txt..."
    .venv/bin/python -m ensurepip --upgrade >/dev/null 2>&1 || true
    .venv/bin/python -m pip install -r requirements.txt
fi
PYTHONPATH=. .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --reload
