#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/uvicorn ] || [ ! -x frontend/node_modules/.bin/vite ]; then
    echo 'Install the native dependencies as described in README.md first.' >&2
    exit 1
fi
web_port=${1:-5173}
export FINLEDGER_API_PORT=${2:-8000}
if [ "$#" -gt 0 ]; then
    export ALLOWED_ORIGINS="http://127.0.0.1:$web_port,http://127.0.0.1:$FINLEDGER_API_PORT"
fi
. .venv/bin/activate
python - "$web_port" "$FINLEDGER_API_PORT" <<'PY'
import socket
import sys

ports = sys.argv[1:]
if ports[0] == ports[1]:
    sys.exit("Choose different web and API ports.")
for port in ports:
    if not port.isdecimal() or not 1 <= int(port) <= 65535:
        sys.exit("Ports must be numbers from 1 to 65535.")
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", int(port)))
        except OSError:
            sys.exit(f"Port {port} is unavailable. Try sh scripts/dev.sh 5180 8020")
PY
if [ -f .venv/pg/data/PG_VERSION ]; then
    pg_port=$(python -c 'from dotenv import load_dotenv
from urllib.parse import urlsplit
import os
load_dotenv(".env")
url = urlsplit(os.environ["DATABASE_URL"])
if url.hostname == "127.0.0.1" and url.port:
    print(url.port)')
    if [ -n "$pg_port" ] && ! pg_ctl -D .venv/pg/data status >/dev/null; then
        pg_ctl -D .venv/pg/data -l .venv/pg/pg.log -o "-p $pg_port -h 127.0.0.1 -k /tmp" start
    fi
fi
(cd backend && alembic current --check-heads)
(cd backend && exec uvicorn main:app --host 127.0.0.1 --port "$FINLEDGER_API_PORT" --no-access-log) &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
trap 'exit 0' INT TERM
attempts=0
until curl -fs "http://127.0.0.1:$FINLEDGER_API_PORT/health" > /dev/null; do
    attempts=$((attempts+1))
    if ! kill -0 "$api" 2>/dev/null || [ "$attempts" -ge 20 ]; then
        echo "API startup failed. Check PostgreSQL, DATABASE_URL and port $FINLEDGER_API_PORT." >&2
        exit 1
    fi
    sleep 1
done
cd frontend
node_modules/.bin/vite --host 127.0.0.1 --port "$web_port" --strictPort
