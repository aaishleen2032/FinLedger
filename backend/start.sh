#!/bin/sh
set -eu
alembic upgrade head
if [ "${ENABLE_DEMO:-false}" = true ]; then
    python seed.py
fi
root_path=""
if [ -n "${API_ROOT_PATH:-}" ]; then
    root_path="--root-path $API_ROOT_PATH"
fi
exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}" --no-access-log $root_path --proxy-headers --forwarded-allow-ips="${TRUSTED_PROXY:-127.0.0.1}"
