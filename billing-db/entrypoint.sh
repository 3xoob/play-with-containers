#!/usr/bin/env bash
set -euo pipefail

export PATH="/usr/lib/postgresql/15/bin:${PATH}"

DATA_DIR="/var/lib/postgresql/data"
DB_NAME="${POSTGRES_DB:-postgres}"
DB_USER="${POSTGRES_USER:-postgres}"
DB_PASSWORD="${POSTGRES_PASSWORD:-postgres}"
DB_PORT="${POSTGRES_PORT:-5432}"

mkdir -p "${DATA_DIR}"
chown -R postgres:postgres "${DATA_DIR}"
chmod 700 "${DATA_DIR}"

if [ ! -s "${DATA_DIR}/PG_VERSION" ]; then
  runuser -u postgres -- initdb -D "${DATA_DIR}" --auth-host=scram-sha-256 --auth-local=trust

  {
    printf "listen_addresses = '*'\n"
    printf "port = %s\n" "${DB_PORT}"
  } >> "${DATA_DIR}/postgresql.conf"

  printf "host all all all scram-sha-256\n" >> "${DATA_DIR}/pg_hba.conf"

  runuser -u postgres -- pg_ctl -D "${DATA_DIR}" -w start

  runuser -u postgres -- psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres <<SQL
DO
\$\$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = '${DB_USER}') THEN
      CREATE ROLE ${DB_USER} LOGIN PASSWORD '${DB_PASSWORD}';
   ELSE
      ALTER ROLE ${DB_USER} WITH LOGIN PASSWORD '${DB_PASSWORD}';
   END IF;
END
\$\$;

SELECT 'CREATE DATABASE ${DB_NAME} OWNER ${DB_USER}'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${DB_NAME}')\gexec

GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};
SQL

  runuser -u postgres -- pg_ctl -D "${DATA_DIR}" -m fast -w stop
fi

exec runuser -u postgres -- postgres -D "${DATA_DIR}" -p "${DB_PORT}" -c listen_addresses='*'
