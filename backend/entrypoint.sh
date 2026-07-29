#!/bin/sh
set -eu

python /app/wait_for_db.py
flask --app wsgi:app db upgrade
flask --app wsgi:app seed

exec gunicorn --bind 0.0.0.0:5000 --workers "${GUNICORN_WORKERS:-2}" wsgi:app
