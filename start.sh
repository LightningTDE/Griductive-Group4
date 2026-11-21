#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
FRONTEND_NODE_MODULES="$FRONTEND_DIR/node_modules"

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"
MODE_SCRIPT="dev"

for arg in "$@"; do
  case "$arg" in
    --prod)
      MODE_SCRIPT="start"
      ;;
    --backend-port=*)
      BACKEND_PORT="${arg#*=}"
      ;;
    --frontend-port=*)
      FRONTEND_PORT="${arg#*=}"
      ;;
  esac
done

if ! command -v uv >/dev/null 2>&1; then
  echo "[Griductive] Error: uv is not installed (https://docs.astral.sh/uv/)." >&2
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "[Griductive] Error: npm is not installed." >&2
  exit 1
fi

if [ ! -d "$ROOT_DIR/.venv" ]; then
  echo "[Griductive] Syncing Python dependencies with uv..."
  uv sync --directory "$ROOT_DIR"
fi

if [ ! -e "$FRONTEND_NODE_MODULES" ]; then
  echo "[Griductive] Installing TypeScript frontend dependencies into frontend/node_modules ..."
  npm --prefix "$FRONTEND_DIR" install
fi

BACKEND_URL="http://127.0.0.1:${BACKEND_PORT}"
FRONTEND_URL="http://localhost:${FRONTEND_PORT}"

echo "[Griductive] Starting Python FastAPI backend (uv) at ${BACKEND_URL} ..."
uv run --directory "$ROOT_DIR" python backend/app/main.py --host 127.0.0.1 --port "$BACKEND_PORT" &
BACKEND_PID=$!

cleanup() {
  if kill -0 "$BACKEND_PID" >/dev/null 2>&1; then
    echo ""
    echo "[Griductive] Stopping Python backend (PID ${BACKEND_PID})..."
    kill "$BACKEND_PID" >/dev/null 2>&1 || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

READY=0
for _ in $(seq 1 40); do
  if ! kill -0 "$BACKEND_PID" >/dev/null 2>&1; then
    echo "[Griductive] Python backend exited unexpectedly." >&2
    exit 1
  fi
  if uv run --directory "$ROOT_DIR" python -c "import urllib.request; urllib.request.urlopen('${BACKEND_URL}/api/health', timeout=2).read()" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 0.4
done

if [ "$READY" -ne 1 ]; then
  echo "[Griductive] Timed out waiting for ${BACKEND_URL}/api/health" >&2
  exit 1
fi

export NEXT_PUBLIC_API_BASE_URL="$BACKEND_URL"
echo "[Griductive] Backend ready. Starting TypeScript frontend (${MODE_SCRIPT}) at ${FRONTEND_URL} ..."
echo "[Griductive] Press Ctrl+C to stop both servers."
npm --prefix "$FRONTEND_DIR" run "$MODE_SCRIPT" -- -p "$FRONTEND_PORT"
