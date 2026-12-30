#!/bin/sh
set -eu
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set ON_ERROR_STOP=1 <<'SQL'
\getenv password DB_APP_PASSWORD
CREATE ROLE finledger LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'password';
ALTER DATABASE finledger OWNER TO finledger;
ALTER SCHEMA public OWNER TO finledger;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
SQL
