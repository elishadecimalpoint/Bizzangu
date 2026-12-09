#!/bin/sh
set -e
case "$1" in
  web)
    python manage.py migrate --noinput
    python manage.py collectstatic --noinput -v0
    python manage.py setup_bizzangu
    exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers "${GUNICORN_WORKERS:-3}" \
      --timeout 60 --access-logfile - --forwarded-allow-ips="*"
    ;;
  worker)
    # Wait for the web container to finish migrations.
    sleep 20
    exec python manage.py run_worker
    ;;
  *)
    exec "$@"
    ;;
esac
