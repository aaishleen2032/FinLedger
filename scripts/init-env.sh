#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
set -C
if test -e .env; then
    echo 'Existing .env left unchanged. Compare with .env.example.' >&2
    exit 1
fi
jwt=$(openssl rand -hex 48)
password=$(openssl rand -hex 32)
app_password=$(openssl rand -hex 32)
sed -e "s/^DB_APP_PASSWORD=$/DB_APP_PASSWORD=$app_password/" -e "s/^JWT_SECRET=$/JWT_SECRET=$jwt/" -e "s/^POSTGRES_PASSWORD=$/POSTGRES_PASSWORD=$password/" .env.example > .env
echo 'Created private .env with local development settings.'
