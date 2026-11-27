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

# Barrido automático de avisos de vencimiento (30 días) en el nodo líder (idempotente con SKIP LOCKED)
if [ "${RUN_VENCIMIENTOS_SCHEDULER:-${RUN_SEED:-false}}" = "true" ]; then
  INTERVALO_VENC="${VENCIMIENTOS_INTERVAL_SECONDS:-21600}"
  echo "[TrámitesVE ${NODE_NAME:-api}] Activando monitor automático de vencimientos (30 días, cada ${INTERVALO_VENC}s)..."
  (
    while true; do
      python manage.py notificar_vencimientos || true
      sleep "${INTERVALO_VENC}"
    done
  ) &
fi

echo "[TrámitesVE ${NODE_NAME:-api}] Iniciando Gunicorn stateless en 0.0.0.0:8000..."
exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-2}" \
  --timeout 60 \
  --access-logfile - \
  --error-logfile -
