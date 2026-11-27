#!/bin/sh
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "postgres" <<-EOSQL
    SELECT 'CREATE DATABASE db_tramitesve'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'db_tramitesve')\gexec

    SELECT 'CREATE DATABASE db_entes_federados'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'db_entes_federados')\gexec
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "db_tramitesve" -f /docker-entrypoint-initdb.d/sql/create_schemas.sql
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "db_entes_federados" -f /docker-entrypoint-initdb.d/sql/init_entes_federados.sql
