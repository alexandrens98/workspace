#!/bin/bash
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

mkdir -p /data/db /var/log/mongodb "$ROOT/backend/storage/originals" "$ROOT/backend/storage/previews" "$ROOT/backend/storage/avatars" "$ROOT/backend/storage/selfies"

if ! pgrep -x mongod >/dev/null 2>&1; then
  mongod --dbpath /data/db --bind_ip 127.0.0.1 --port 27017 --logpath /var/log/mongodb/mongod.log --fork
fi

export PYTHONPATH="$ROOT/backend"
cd "$ROOT/backend"
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

cd "$ROOT/frontend"
if [ ! -d node_modules ]; then
  npm install
fi
npm run dev &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait $FRONTEND_PID
