#!/bin/sh
# Executed by the official PostgreSQL entry point on an empty data directory.
AFET360_ROLE_PASSWORD="$(cat /run/secrets/db_app_password)" \
  psql --no-psqlrc --set ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password AFET360_ROLE_PASSWORD
BEGIN;
CREATE ROLE afet360_app LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
REVOKE ALL ON DATABASE afet360 FROM PUBLIC;
GRANT CONNECT ON DATABASE afet360 TO afet360_app;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO afet360_app;
COMMIT;
SQL
