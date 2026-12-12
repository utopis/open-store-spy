#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

# Preserve PORT if explicitly provided in the calling environment
ENV_PORT="${PORT:-}"

# 1. Auto-create .env from .env.example if missing
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  echo "==> Creating .env from .env.example"
  cp .env.example .env
fi

# Load defaults from .env
if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

# Environment PORT always overrides .env; fallback to 8103
PORT="${ENV_PORT:-${PORT:-8103}}"

# Validate PORT is numeric
if ! [[ "$PORT" =~ ^[0-9]+$ ]] || [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
  echo "Error: Invalid PORT value '${PORT}'. Use a port number between 1 and 65535." >&2
  exit 1
fi

# Fail fast with a clear message if the port is already in use
if command -v python3 >/dev/null 2>&1; then
  if ! python3 -c "import socket, sys; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('0.0.0.0', int(sys.argv[1]))); s.close()" "$PORT" 2>/dev/null; then
    echo "Error: Port ${PORT} is already in use." >&2
    echo "Stop the process using port ${PORT}, or start on another port with: PORT=8104 ./start.sh" >&2
    exit 1
  fi
fi

# 2. Create Python 3.13 venv & install dependencies if missing
if ! command -v uv >/dev/null 2>&1; then
  echo "Error: uv is not installed. Install it from https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 1
fi
if [ ! -d ".venv" ]; then
  echo "==> Creating Python virtual environment (.venv) via uv"
  uv venv --python 3.13 .venv
  uv pip install -e ".[dev]"
fi

# 3. Build React frontend if web/dist is missing
if [ ! -f "web/dist/index.html" ]; then
  echo "==> Building frontend (web/dist)"
  (cd web && npm install && npm run build)
fi

echo ""
echo "=========================================================="
echo "  Open Store Spy — Free Trendtrack Alternative"
echo "  Store Spy, Change Watcher & Live Meta Ads"
echo "==> Open http://localhost:${PORT}"
echo "=========================================================="
echo ""

export PORT
exec uv run uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
