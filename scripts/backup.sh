#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")/.."
directory=${BACKUP_DIR:-"$HOME/finledger-backups"}
mkdir -p "$directory"
archive="$directory/finledger-$(date -u +%Y%m%dT%H%M%SZ).dump"
temporary=$(mktemp "$directory/.incomplete.XXXXXX")
trap 'rm -f "$temporary"' EXIT
docker compose exec -T db pg_dump -U postgres -d finledger -Fc --no-acl > "$temporary"
docker compose exec -T db pg_restore --list < "$temporary" > /dev/null
ln "$temporary" "$archive"
printf '%s\n' "$archive"
