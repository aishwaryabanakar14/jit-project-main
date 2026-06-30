#!/usr/bin/env bash
# Start all three services (recommendsys ML, backend, frontend) for local testing.
# Sets up venvs/deps if missing, seeds the DB, then runs everything with one Ctrl-C
# to stop them all.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
PYTHON="${PYTHON:-python3}"

setup_py() {
  local dir="$1"
  cd "$ROOT/$dir"
  if [ ! -d .venv ]; then
    echo "[$dir] creating venv + installing deps…"
    "$PYTHON" -m venv .venv
    ./.venv/bin/pip install -q --upgrade pip
    ./.venv/bin/pip install -q -r requirements.txt
  fi
}

echo "==> Setting up backend"
setup_py backend
echo "==> Seeding database (idempotent)"
cd "$ROOT/backend" && ./.venv/bin/python -m scripts.seed

echo "==> Setting up recommendsys (ML)"
setup_py recommendsys

echo "==> Setting up frontend"
cd "$ROOT/frontend"
[ -d node_modules ] || npm install

pids=()
cleanup() {
  echo; echo "Stopping services…"
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT INT TERM

echo "==> Starting ML service on :8001"
cd "$ROOT/recommendsys" && ./.venv/bin/uvicorn app.main:app --port 8001 &
pids+=($!)

echo "==> Starting backend on :8000"
cd "$ROOT/backend" && ./.venv/bin/uvicorn app.main:app --port 8000 &
pids+=($!)

echo "==> Starting frontend on :5173"
cd "$ROOT/frontend" && npm run dev &
pids+=($!)

echo
echo "All services starting:"
echo "  Frontend : http://localhost:5173"
echo "  Backend  : http://localhost:8000/docs"
echo "  ML       : http://localhost:8001/health"
echo "  Login    : demo / password123"
echo "Press Ctrl-C to stop all."
wait
