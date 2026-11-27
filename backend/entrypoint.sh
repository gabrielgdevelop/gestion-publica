#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "[TrámitesVE ${NODE_NAME:-api}] Aplicando migraciones en db_tramitesve..."
  python manage.py migrate --noinput
fi

if [ "${RUN_SEED:-true}" = "true" ]; then
  echo "[TrámitesVE ${NODE_NAME:-api}] Ejecutando seed_data idempotente..."
  python manage.py seed_data
fi

echo "[TrámitesVE ${NODE_NAME:-api}] Iniciando Gunicorn stateless en 0.0.0.0:8000..."
exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-2}" \
  --timeout 60 \
  --access-logfile - \
  --error-logfile -
