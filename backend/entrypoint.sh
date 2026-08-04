#!/bin/sh
set -e

python manage.py migrate --noinput

# Optional: auto-create an admin account on startup, since free-tier Render
# has no Shell access to run `create_admin` manually. Only runs if all three
# vars are set; safe to leave set permanently since --if-not-exists makes
# this a no-op after the first successful run.
if [ -n "$ADMIN_USERNAME" ] && [ -n "$ADMIN_EMAIL" ] && [ -n "$ADMIN_PASSWORD" ]; then
    python manage.py create_admin \
        --username "$ADMIN_USERNAME" \
        --email "$ADMIN_EMAIL" \
        --password "$ADMIN_PASSWORD" \
        --first-name "${ADMIN_FIRST_NAME:-}" \
        --last-name "${ADMIN_LAST_NAME:-}" \
        --if-not-exists
fi

exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers "${WEB_CONCURRENCY:-1}" \
    --timeout 60 \
    --access-logfile - \
    --error-logfile - \
    --log-level "${GUNICORN_LOG_LEVEL:-info}"
