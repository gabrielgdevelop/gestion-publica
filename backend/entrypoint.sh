#!/bin/sh
set -e

echo "[TrámitesVE Backend] Aplicando migraciones en los 6 esquemas PostgreSQL..."
python manage.py migrate --noinput

if [ "${RUN_SEED:-true}" = "true" ]; then
  echo "[TrámitesVE Backend] Ejecutando seed_data idempotente (SAIME · SAREN · SENIAT · MINCYT)..."
  python manage.py seed_data
fi

echo "[TrámitesVE Backend] Iniciando servidor Django en 0.0.0.0:8000..."
exec python manage.py runserver 0.0.0.0:8000
